from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from io import BytesIO
import json
import os

class Demo(SimpleHTTPRequestHandler):
    def send_head(self):
        if urlsplit(self.path).path == "/demo/access-config.js":
            account = os.environ.get("ESTU_DEMO_USERWAY_ACCOUNT", "").strip()
            body = f"window.estuDemoUserWayAccount = {json.dumps(account)};".encode("utf8")
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            return BytesIO(body)
        path = Path(self.translate_path(self.path)).resolve()
        root = Path.cwd()
        if path == root:
            self.path = "/index.html"
        elif path not in [root/"index.html", root/"widget.js"] and not any(
            path.is_relative_to(root/d) and path.is_file() for d in ("assets","demo")
        ):
            return self.send_error(404)
        return super().send_head()

class DemoServer(ThreadingHTTPServer):
    request_queue_size = 64


print("http://127.0.0.1:8190", flush=True)
DemoServer(("127.0.0.1",8190), Demo).serve_forever()
