"""Proxy: every change to a document passes a role check."""
ROLES = ("Owner", "Editor", "Viewer")

class AccessDenied(Exception):
    pass

class DocumentProxy:
    def __init__(self, document, role):
        if role not in ROLES:
            raise ValueError("Unknown role.")
        self._doc, self.role = document, role

    @property
    def can_edit(self):
        return self.role != "Viewer"

    def _require(self, action):
        if not self.can_edit:
            raise AccessDenied(f"Viewers can't {action}. Ask the owner for edit access.")

    def read(self):
        return self._doc.content

    def save(self, text, label="Saved"):
        self._require("edit this document")
        if text != self._doc.content:
            self._doc.write(text)
            self._doc.history.push(self._doc.create_snapshot(label, self.role))

    def restore(self, index):
        self._require("restore versions")
        self._doc.restore(self._doc.history.get(index))
