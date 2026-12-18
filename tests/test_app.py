import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import unittest
from service import Workspace
from patterns.proxy import AccessDenied
from patterns.decorator import build_exporter

class T(unittest.TestCase):
    def setUp(self):
        self.w=Workspace(); self.i=self.w.state(None,"Owner")["doc"]["id"]
    def doc(self): return self.w.state(self.i,"Owner")["doc"]["content"]
    def do(self,a,role="Owner",**k): return self.w.perform(a,{"id":self.i,"role":role,**k})
    def test_factory(self):
        for k in ("text","sheet","note"):
            n=self.w.create({"role":"Owner","name":k,"kind":k})["id"]
            self.assertEqual(self.w.state(n,"Owner")["doc"]["kind"],k)
    def test_composite(self):
        t=self.w.root.to_dict()
        self.assertEqual(t["size"],sum(c["size"] for c in t["children"]))
    def test_proxy(self):
        before=self.doc()
        with self.assertRaises(AccessDenied): self.do("save","Viewer",content="x")
        with self.assertRaises(AccessDenied): self.do("restore","Viewer",index=0)
        self.assertEqual(before,self.doc())
    def test_decorator(self):
        plain=build_exporter([]).export("abc"*100)
        self.assertLess(len(build_exporter(["compress"]).export("abc"*100)),len(plain))
    def test_memento(self):
        before=self.doc(); self.do("save",content="changed"); self.do("restore",index=0)
        self.assertEqual(before,self.doc())
    def test_lww(self):
        self.do("conflict",strategy="Last write wins"); self.assertIn("Bob:",self.doc()); self.assertNotIn("Alice:",self.doc())
    def test_keep_both(self):
        self.do("conflict",strategy="Keep both versions"); self.assertIn("Bob:",self.doc()); self.assertIn("Alice:",self.doc())
    def test_owner(self):
        self.do("conflict",strategy="Owner priority"); self.assertIn("Alice:",self.doc()); self.assertNotIn("Bob:",self.doc())
    def test_observer(self):
        self.do("save",content="z"); self.assertIn("saved",self.w.log.entries[0]["message"])
class TreeTests(unittest.TestCase):
    def setUp(self):
        self.w = Workspace()
        self.root = self.w.root.id
        self.projects = self.w.root.children[0]
        self.notes = self.w.root.children[1]

    def test_create_folder(self):
        n = self.w.create_folder({"role": "Owner", "name": "Archive", "parent": self.root})["id"]
        self.assertIn(n, [c.id for c in self.w.root.children])

    def test_move_document(self):
        self.w.move({"role": "Editor", "node": self.notes.id, "target": self.projects.id})
        self.assertIn(self.notes, self.projects.children)
        self.assertNotIn(self.notes, self.w.root.children)

    def test_move_folder_into_itself_is_refused(self):
        sub = self.w.create_folder({"role": "Owner", "name": "Sub", "parent": self.projects.id})["id"]
        with self.assertRaises(ValueError):
            self.w.move({"role": "Owner", "node": self.projects.id, "target": sub})
        self.assertIn(self.projects, self.w.root.children)

    def test_viewer_cannot_change_tree(self):
        with self.assertRaises(AccessDenied):
            self.w.create_folder({"role": "Viewer", "name": "X", "parent": self.root})
        with self.assertRaises(AccessDenied):
            self.w.move({"role": "Viewer", "node": self.notes.id, "target": self.projects.id})

if __name__ == "__main__":
    unittest.main()
