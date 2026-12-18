"""Run: python app.py, then open http://127.0.0.1:8000 (standard library only)."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from urllib.parse import parse_qs, urlparse
from patterns.proxy import AccessDenied
from service import Workspace

PAGE = Path(__file__).parent / "static" / "index.html"
workspace, lock = Workspace(), Lock()

class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        payload = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def run(self, work):
        try:
            with lock:
                self.reply(200, work())
        except AccessDenied as error:
            self.reply(403, {"error": str(error)})
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self.reply(400, {"error": str(error)})

    def do_GET(self):
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        if url.path == "/":
            self.reply(200, PAGE.read_bytes(), "text/html")
        elif url.path == "/api/state":
            self.run(lambda: workspace.state(query.get("id"), query.get("role", "Owner")))
        else:
            self.reply(404, {"error": "Not found"})

    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json":
            return self.reply(415, {"error": "JSON required"})
        def work():
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            action = self.path.removeprefix("/api/")
            if action in ("create", "create_folder", "move"):
                return getattr(workspace, action)(data)
            return workspace.perform(action, data)
        self.run(work)

    def log_message(self, *args):
        pass

if __name__ == "__main__":
    print("CloudSync Studio: http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
