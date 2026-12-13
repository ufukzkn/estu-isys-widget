"""Local demo server: static demo pages plus a stand-in for the İŞYS submission API."""
from email.parser import BytesParser
from email.policy import HTTP
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json
import secrets

API = "/api/talep"
MAX_BODY = 6 * 1024 * 1024


class Demo(SimpleHTTPRequestHandler):
    def send_head(self):
        path = Path(self.translate_path(self.path)).resolve()
        root = Path.cwd()
        if path == root:
            self.path = "/index.html"
        elif path not in [root/"index.html", root/"widget.js"] and not any(
            path.is_relative_to(root/d) and path.is_file() for d in ("assets", "demo")
        ):
            return self.send_error(404)
        return super().send_head()

    def do_POST(self):
        if urlsplit(self.path).path != API:
            return self.send_error(404)
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self.send_error(413)
        body = self.rfile.read(length)
        head = f"Content-Type: {self.headers.get('Content-Type', '')}\r\n\r\n".encode()
        form = BytesParser(policy=HTTP).parsebytes(head + body)
        if not form.is_multipart():
            return self.send_error(400)
        # Nothing is stored or forwarded. The fields are printed so the payload can be inspected.
        talep_id = secrets.token_hex(4).upper()
        print(f"\nTalep {talep_id}", flush=True)
        for part in form.iter_parts():
            name = part.get_param("name", header="content-disposition")
            filename = part.get_filename()
            value = f"[dosya: {filename}]" if filename else part.get_payload(decode=True).decode("utf-8", "replace").strip()
            print(f"  {name}: {value}", flush=True)
        reply = json.dumps({"id": talep_id}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)


class DemoServer(ThreadingHTTPServer):
    request_queue_size = 64


print("http://127.0.0.1:8190", flush=True)
DemoServer(("127.0.0.1", 8190), Demo).serve_forever()
