"""Composite: folders and documents share one Node interface."""
from abc import ABC, abstractmethod
from uuid import uuid4

class Node(ABC):
    def __init__(self, name):
        self.id, self.name = uuid4().hex[:8], name

    @abstractmethod
    def size(self) -> int: ...

    def walk(self):
        yield self

    def to_dict(self):
        return {"id": self.id, "name": self.name, "size": self.size()}

class Folder(Node):
    def __init__(self, name):
        super().__init__(name)
        self.children = []

    def add(self, node):
        self.children.append(node)
        return node

    def size(self):
        return sum(child.size() for child in self.children)

    def walk(self):
        yield self
        for child in self.children:
            yield from child.walk()

    def to_dict(self):
        return super().to_dict() | {"children": [c.to_dict() for c in self.children]}
