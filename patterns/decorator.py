"""Decorator: export layers wrap one another at run time."""
import base64, hashlib, zlib
from abc import ABC, abstractmethod
from datetime import datetime

class Exporter(ABC):
    @abstractmethod
    def export(self, text: str) -> bytes: ...

class PlainExporter(Exporter):
    def export(self, text):
        return text.encode("utf-8")

class ExportLayer(Exporter):
    def __init__(self, inner: Exporter):
        self._inner = inner

    def export(self, text):
        return self.transform(self._inner.export(text))

    @abstractmethod
    def transform(self, data: bytes) -> bytes: ...

class Compression(ExportLayer):
    def transform(self, data):
        return zlib.compress(data)

class Encryption(ExportLayer):
    """Demonstration XOR cipher plus Base64. Not secure for real data."""
    KEY = hashlib.sha256(b"cloudsync-demo-key").digest()

    def transform(self, data):
        return base64.b64encode(bytes(b ^ self.KEY[i % 32] for i, b in enumerate(data)))

class AuditLog(ExportLayer):
    def transform(self, data):
        stamp = datetime.now().isoformat(timespec="seconds")
        digest = hashlib.sha256(data).hexdigest()[:16]
        return f"# exported {stamp} sha256:{digest}\n".encode() + data

LAYERS = {"compress": Compression, "encrypt": Encryption, "audit": AuditLog}

def build_exporter(selected):
    exporter = PlainExporter()
    for name, layer in LAYERS.items():  # fixed, predictable wrapping order
        if name in selected:
            exporter = layer(exporter)
    return exporter

def preview(data: bytes):
    try:
        text = data.decode("utf-8")
        if all(c.isprintable() or c in "\r\n\t" for c in text):
            return text
    except UnicodeDecodeError:
        pass
    return "[binary, shown as Base64]\n" + base64.b64encode(data).decode()
