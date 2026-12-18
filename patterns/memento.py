"""Memento: opaque snapshots and the caretaker that stores them."""
from dataclasses import dataclass, field
from datetime import datetime

@dataclass(frozen=True)
class Snapshot:
    label: str
    author: str
    _state: str  # only the originator (Document) reads this
    time: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))

class History:
    def __init__(self):
        self._items = []

    def push(self, snapshot):
        self._items.append(snapshot)

    def get(self, index):
        if not 0 <= index < len(self._items):
            raise ValueError("That version no longer exists.")
        return self._items[index]

    def describe(self):
        return [{"index": i, "label": s.label, "author": s.author, "time": s.time}
                for i, s in reversed(list(enumerate(self._items)))]
