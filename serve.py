"""Local demo server: static demo pages plus a stand-in for the İŞYS API."""
from email.parser import BytesParser
from email.policy import HTTP
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
import json
import os
import re
import urllib.error
import urllib.request

from store import Invalid, open_store

API = "/api/talep"
MAX_BODY = 6 * 1024 * 1024
PAGES = ["index.html", "kurulum.html", "widget.js"]
# With ISYS_API_URL (e.g. http://127.0.0.1:8191) the requests go to the real API in api/ instead.
API_URL = os.environ.get("ISYS_API_URL")
store = None if API_URL else open_store()


class Demo(SimpleHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def forward(self, body=None):
        names = ["Content-Type", "Origin", "Referer"]
        headers = {name: self.headers[name] for name in names if self.headers[name]}
        request = urllib.request.Request(API_URL + self.path, body, headers)
        try:
            answer = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=20)
        except urllib.error.HTTPError as error:
            answer = error
        self.send_json(answer.status, json.loads(answer.read() or b"{}"))

    def do_GET(self):
        path = urlsplit(self.path).path
        if API_URL and path.startswith(API + "/"):
            return self.forward()
        if path == API + "/secenekler":
            return self.send_json(200, store.lists())
        if path.startswith(API + "/widget/"):
            # The page that asks: Origin on cross-site requests, otherwise the Referer.
            asker = urlsplit(self.headers.get("Origin") or self.headers.get("Referer") or "").hostname
            widget = store.widget(unquote(path[len(API) + 8:]), asker)
            return self.send_json(200, widget) if widget else self.send_json(404, {})
        if path.startswith(API + "/"):
            talep = store.find(unquote(path[len(API) + 1:]).strip().upper())
            return self.send_json(200, talep) if talep else self.send_json(404, {})
        if self.send_demo_page():
            return
        return super().do_GET()

    def send_demo_page(self):
        """Serves a copied unit page with demo/nav.js, the way back to the list.

        With ?gorunum=sohbet the widget gets the chat layout, and the query is carried
        over to the page's own demo links so the layout stays between the unit's pages."""
        url = urlsplit(self.path)
        file = Path(self.translate_path(url.path)).resolve()
        if not (file.suffix == ".html" and file.is_file() and file.is_relative_to(Path.cwd() / "demo")):
            return False
        html = file.read_text(encoding="utf-8")
        head, _, tail = html.rpartition("</body>")
        html = head + '<script defer src="/demo/nav.js"></script></body>' + tail
        if parse_qs(url.query).get("gorunum") == ["sohbet"]:
            html = html.replace('src="/widget.js"', 'data-gorunum="sohbet" src="/widget.js"', 1)
            html = re.sub(r'href="((?:index|duyuru-\d+)\.html)"', r'href="\1?gorunum=sohbet"', html)
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        return True

    def send_head(self):
        path = Path(self.translate_path(self.path)).resolve()
        root = Path.cwd()
        if path == root:
            self.path = "/index.html"
        elif path not in [root/name for name in PAGES] and not any(
            path.is_relative_to(root/d) and path.is_file() for d in ("assets", "demo")
        ):
            return self.send_error(404)
        return super().send_head()

    def end_headers(self):
        # Yerel denemede widget.js değişince tarayıcı eski kopyayı kullanmasın.
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_POST(self):
        if urlsplit(self.path).path != API:
            return self.send_error(404)
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self.send_error(413)
        body = self.rfile.read(length)
        if API_URL:
            return self.forward(body)
        head = f"Content-Type: {self.headers.get('Content-Type', '')}\r\n\r\n".encode()
        form = BytesParser(policy=HTTP).parsebytes(head + body)
        if not form.is_multipart():
            return self.send_error(400)
        fields, files = {}, {}
        for part in form.iter_parts():
            name = part.get_param("name", header="content-disposition")
            filename = part.get_filename()
            if filename:
                files[name] = filename
            fields[name] = f"[dosya: {filename}]" if filename else \
                part.get_payload(decode=True).decode("utf-8", "replace").strip()
        try:
            talep_no = store.add(fields, files.get("dosyaurl"), fields)
        except Invalid as error:
            print(f"\nGeçersiz talep: {error}", flush=True)
            return self.send_json(400, {})
        print(f"\nTalep {talep_no}", flush=True)
        for name, value in fields.items():
            print(f"  {name}: {value}", flush=True)
        self.send_json(200, {"TalepNo": talep_no})


class DemoServer(ThreadingHTTPServer):
    request_queue_size = 64


# In a container the server must listen on every interface; locally only on this computer.
HOST = os.environ.get("ISYS_HOST", "127.0.0.1")
print(f"http://127.0.0.1:8190  (veri: {API_URL or store.name})", flush=True)
DemoServer((HOST, 8190), Demo).serve_forever()
