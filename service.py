"""Application facade that connects the components."""
from patterns.composite import Folder, Node
from patterns.decorator import build_exporter, preview
from patterns.factory import CREATORS, Document
from patterns.observer import ActivityLog, EventBus, SyncStatus
from patterns.proxy import AccessDenied, DocumentProxy
from patterns.strategy import STRATEGIES, Edit

class Workspace:
    def __init__(self):
        self.bus, self.log, self.status = EventBus(), ActivityLog(), SyncStatus()
        self.bus.subscribe(self.log)
        self.bus.subscribe(self.status)
        self.root = Folder("My Drive")
        work = self.root.add(Folder("Projects"))
        work.add(CREATORS["text"].create("Product brief", "CloudSync\n\nShared documents for small teams."))
        work.add(CREATORS["sheet"].create("Budget", "Item,Quantity,Price\nHosting,1,40\n"))
        self.root.add(CREATORS["note"].create("Meeting notes", "- Review the launch plan"))

    def _find(self, node_id, kind):
        for node in self.root.walk():
            if node.id == node_id and isinstance(node, kind):
                return node
        raise ValueError("Item not found.")

    def state(self, doc_id, role):
        docs = [n for n in self.root.walk() if isinstance(n, Document)]
        doc = self._find(doc_id, Document) if doc_id else docs[0]
        proxy = DocumentProxy(doc, role)
        return {"tree": self.root.to_dict(), "doc": doc.to_dict() | {"content": proxy.read()},
                "canEdit": proxy.can_edit, "history": doc.history.describe(),
                "events": self.log.entries, "sync": self.status.text,
                "strategies": list(STRATEGIES)}

    def perform(self, action, data):
        role = data["role"]
        if action == "role":
            self.bus.publish(f"Role changed to {role}", "info")
            return {}
        doc = self._find(data["id"], Document)
        proxy = DocumentProxy(doc, role)
        try:
            return getattr(self, f"_do_{action}")(doc, proxy, data)
        except AccessDenied as error:
            self.bus.publish(str(error), "denied")
            raise

    def _do_save(self, doc, proxy, data):
        proxy.save(data["content"])
        self.bus.publish(f"{proxy.role} saved {doc.name}")
        return {}

    def _do_restore(self, doc, proxy, data):
        proxy.restore(data["index"])
        self.bus.publish(f"{proxy.role} restored {doc.name}")
        return {}

    def _do_export(self, doc, proxy, data):
        layers = data.get("layers", [])
        result = preview(build_exporter(layers).export(proxy.read()))
        self.bus.publish(f"Exported {doc.name} ({', '.join(layers) or 'plain'})")
        return {"preview": result}

    def _do_conflict(self, doc, proxy, data):
        base = proxy.read()
        first = Edit("Alice", "Owner", base + "\nAlice: approved for release.", 1)
        second = Edit("Bob", "Editor", base + "\nBob: please delay one week.", 2)
        name = data["strategy"]
        proxy.save(STRATEGIES[name].resolve(first, second), f"Merged: {name}")
        self.bus.publish(f"Alice and Bob edited {doc.name}; resolved by {name.lower()}", "conflict")
        return {}

    def _require_editor(self, role, action):
        if role == "Viewer":
            message = f"Viewers can't {action}."
            self.bus.publish(message, "denied")
            raise AccessDenied(message)

    def _unique(self, parent, name):
        if any(child.name.lower() == name.lower() for child in parent.children):
            raise ValueError(f"'{name}' already exists in {parent.name}.")

    def create_folder(self, data):
        role, name = data["role"], data["name"].strip()
        self._require_editor(role, "create folders")
        if not name:
            raise ValueError("Enter a folder name.")
        parent = self._find(data.get("parent") or self.root.id, Folder)
        self._unique(parent, name)
        folder = parent.add(Folder(name))
        self.bus.publish(f"{role} created folder {name}")
        return {"id": folder.id}

    def move(self, data):
        role = data["role"]
        self._require_editor(role, "move items")
        node, target = self._find(data["node"], Node), self._find(data["target"], Folder)
        if node is self.root:
            raise ValueError("The root folder can't be moved.")
        if target in node.walk():
            raise ValueError("A folder can't be moved into itself.")
        parent = next(p for p in self.root.walk() if isinstance(p, Folder) and node in p.children)
        if parent is target:
            return {}
        self._unique(target, node.name)
        parent.children.remove(node)
        target.add(node)
        self.bus.publish(f"{role} moved {node.name} to {target.name}")
        return {}

    def create(self, data):
        role, name = data["role"], data["name"].strip()
        self._require_editor(role, "create documents")
        if not name:
            raise ValueError("Enter a document name.")
        parent = self._find(data.get("parent") or self.root.id, Folder)
        self._unique(parent, name)
        doc = parent.add(CREATORS[data["kind"]].create(name, author=role))
        self.bus.publish(f"{role} created {name}")
        return {"id": doc.id}
