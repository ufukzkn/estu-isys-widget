from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

class Demo(SimpleHTTPRequestHandler):
    def send_head(self):
        path = Path(self.translate_path(self.path)).resolve()
        root = Path.cwd()
        if path == root:
            self.path = "/index.html"
        elif path not in [root/"index.html", root/"widget.js"] and not any(
            path.is_relative_to(root/d) and path.is_file() for d in ("assets","demo")
        ):
            return self.send_error(404)
        return super().send_head()

print("http://127.0.0.1:8190", flush=True)
ThreadingHTTPServer(("127.0.0.1",8190), Demo).serve_forever()
