"""Observer: the event bus notifies every subscriber."""
from abc import ABC, abstractmethod
from datetime import datetime

class Subscriber(ABC):
    @abstractmethod
    def notify(self, message: str, status: str): ...

class EventBus:
    def __init__(self):
        self._subscribers = []

    def subscribe(self, subscriber: Subscriber):
        self._subscribers.append(subscriber)

    def publish(self, message, status="success"):
        for subscriber in self._subscribers:
            subscriber.notify(message, status)

class ActivityLog(Subscriber):
    def __init__(self):
        self.entries = []

    def notify(self, message, status):
        entry = {"time": datetime.now().strftime("%H:%M:%S"), "message": message, "status": status}
        self.entries = [entry, *self.entries][:100]

class SyncStatus(Subscriber):
    text = "All changes synced"

    def notify(self, message, status):
        self.text = {"conflict": "Conflict resolved", "denied": "Change blocked"}.get(status, "All changes synced")
