"""Strategy: interchangeable ways to resolve two concurrent edits."""
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass(frozen=True)
class Edit:
    author: str
    role: str
    text: str
    order: int

class ConflictStrategy(ABC):
    @abstractmethod
    def resolve(self, first: Edit, second: Edit) -> str: ...

class LastWriteWins(ConflictStrategy):
    def resolve(self, first, second):
        return max(first, second, key=lambda e: e.order).text

class KeepBoth(ConflictStrategy):
    def resolve(self, first, second):
        return "\n".join(f"<<< {e.author}'s version\n{e.text}\n>>>" for e in (first, second))

class OwnerPriority(ConflictStrategy):
    def resolve(self, first, second):
        return next((e for e in (first, second) if e.role == "Owner"), second).text

STRATEGIES = {"Last write wins": LastWriteWins(), "Keep both versions": KeepBoth(),
              "Owner priority": OwnerPriority()}
