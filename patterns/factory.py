"""Factory Method: each creator decides which Document subclass to build."""
from abc import ABC, abstractmethod
from .composite import Node
from .memento import History, Snapshot

class Document(Node):
    kind, template = "document", ""

    def __init__(self, name, content=None):
        super().__init__(name)
        self._content = self.template if content is None else content
        self.history = History()

    @property
    def content(self):
        return self._content

    def write(self, text):
        self._content = text

    def create_snapshot(self, label, author):
        return Snapshot(label, author, self._content)

    def restore(self, snapshot):
        self._content = snapshot._state

    def size(self):
        return len(self._content.encode("utf-8"))

    def to_dict(self):
        return super().to_dict() | {"kind": self.kind}

class TextDocument(Document):
    kind, template = "text", "Untitled document\n\nStart writing here."

class Spreadsheet(Document):
    kind, template = "sheet", "Item,Quantity,Price\n"

class Note(Document):
    kind, template = "note", "- "

class DocumentCreator(ABC):
    @abstractmethod
    def factory_method(self, name, content) -> Document: ...

    def create(self, name, content=None, author="System"):
        doc = self.factory_method(name, content)
        doc.history.push(doc.create_snapshot("Created", author))
        return doc

class TextCreator(DocumentCreator):
    def factory_method(self, name, content):
        return TextDocument(name, content)

class SheetCreator(DocumentCreator):
    def factory_method(self, name, content):
        return Spreadsheet(name, content)

class NoteCreator(DocumentCreator):
    def factory_method(self, name, content):
        return Note(name, content)

CREATORS = {"text": TextCreator(), "sheet": SheetCreator(), "note": NoteCreator()}
