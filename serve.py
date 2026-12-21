"""Local demo server: static demo pages plus a stand-in for the İŞYS API."""
from datetime import datetime, timezone
from email.parser import BytesParser
from email.policy import HTTP
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
import json
import re
import secrets

API = "/api/talep"
MAX_BODY = 6 * 1024 * 1024
PAGES = ["index.html", "kurulum.html", "widget.js"]
# Rows of İŞYS's lookup tables, the shape the widget reads from /api/talep/secenekler.
# Names and ids are copied from the İŞYS forms; TalepTipiID and Durums are made up for the demo.
TABLOLAR = {
    "TalepTipis": [{"TalepTipiID": i, "TalepTipiAdi": ad} for i, ad in
                   enumerate(["Bilgi Talebi", "İstek", "Memnuniyet", "Öneri", "Şikayet"], 1)],
    "Birimlers": [{"BirimID": i, "BirimAdi": ad} for i, ad in {
        1: "Hiçbir fikrim yok", 2: "Fen Fakültesi", 3: "Havacılık ve Uzay Bilimleri Fakültesi",
        4: "Mimarlık ve Tasarım Fakültesi", 5: "Mühendislik Fakültesi", 6: "Spor Bilimleri Fakültesi",
        7: "Lisansüstü Eğitim Enstitüsü", 8: "Ulaştırma Bilimleri Enstitüsü",
        9: "Yer ve Uzay Bilimleri Enstitüsü", 10: "Porsuk Meslek Yüksekokulu",
        11: "Ulaştırma Meslek Yüksekokulu",
        12: "Açık ve Uzaktan Eğitim Uygulama ve Araştırma Merkezi",
        13: "Çevre Sorunları Uygulama ve Araştırma Merkezi",
        14: "İleri Teknolojilwe Uygulama ve Araştırma Merkezi",
        15: "Sivil Havacılık Uygulama ve Araştırma Merkezi", 16: "Rektörlük",
        17: "Genel Sekreterlik( Hukuk Müşavirliği / Daire Başkanlığı / Döner Sermaye İşletme Müdürülüğü )",
        18: "Birimler / Bölümler / Koordinatörlükler / Ofisler", 19: "Komisyon / Kurullar",
        20: "Bilgisayar ve Bilişim Bilimleri Fakültesi", 21: "Bilişim Teknolojileri Meslek Yüksekokulu",
    }.items()],
    "Konus": [{"KonuID": i, "KonuAdi": ad, "KonuSiraNo": sira} for sira, (i, ad) in enumerate([
        (2, "Akreditasyon"), (3, "Bakım Onarım"), (4, "Bilişim Sistemi"), (5, "Duyuru/Bilgilendirme"),
        (6, "Eğitim Faaliyetleri/Talepleri"), (7, "Fiziki Mekan"), (8, "Güvenlik"),
        (9, "İş Sağlığı ve Güvenliği"), (16, "Kalite Süreçleri"), (10, "Kişisel Bilgi-Belge Talebi"),
        (11, "Paydaş İlişkileri"), (12, "Personel İşlemleri"), (13, "Sağlık Hizmetleri/İmkanları"),
        (14, "Temizlik"), (15, "Ulaşım"), (1, "Diğer")], 1)],
    "KullaniciTipis": [{"KullaniciTipiID": i, "KullaniciTipiAdi": ad} for i, ad in enumerate([
        "Diğer/Misafir", "Akademik Personel", "İdari Personel", "Sözleşmeli İşçi",
        "Emekli Personel", "Öğrenci", "Mezun"], 1)],
}
DURUMLAR = {1: ("Alındı", "Talebiniz ilgili birime iletilmeyi bekliyor.")}
# Requests live in memory only and vanish when the server stops.
talepler = {}


def ad(tablo, kimlik):
    """Name of the row with this id, the way a JOIN on the real tables would give it."""
    id_col, name_col = list(TABLOLAR[tablo][0])[:2]
    return next((row[name_col] for row in TABLOLAR[tablo] if str(row[id_col]) == str(kimlik)), None)


def sorgu_yaniti(talep):
    """The status query answer: the request with names joined in, without contact details."""
    durum, aciklama = DURUMLAR[talep["DurumID"]]
    return {
        "TalepNo": talep["TalepNo"], "DurumAdi": durum, "DurumAciklama": aciklama,
        "TalepTipiAdi": ad("TalepTipis", talep["TalepTipiID"]),
        "BirimAdi": ad("Birimlers", talep["BirimID"]), "KonuAdi": ad("Konus", talep["KonuID"]),
        **{key: talep[key] for key in ["TalepTarihi", "TalepIslemeAlinmaTarihi", "TalepSonlanmaTarihi",
                                       "Aciklama", "dosyaurl", "CevapAciklama", "cevapdosyaurl"]},
    }


class Demo(SimpleHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == API + "/secenekler":
            return self.send_json(200, TABLOLAR)
        if path.startswith(API + "/"):
            talep = talepler.get(unquote(path[len(API) + 1:]).strip().upper())
            return self.send_json(200, sorgu_yaniti(talep)) if talep else self.send_json(404, {})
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
        talep_no = secrets.token_hex(4).upper()
        # A Taleps row without the contact columns: those are printed, not stored.
        talepler[talep_no] = {
            "TalepNo": talep_no, "TalepTipiID": fields.get("TalepTipiID"),
            "BirimID": fields.get("BirimID"), "KonuID": fields.get("KonuID"),
            "KullaniciTipiID": fields.get("KullaniciTipiID"), "Aciklama": fields.get("Aciklama"),
            "dosyaurl": files.get("dosyaurl"), "DurumID": 1,
            "TalepTarihi": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "TalepIslemeAlinmaTarihi": None, "TalepSonlanmaTarihi": None,
            "CevapAciklama": None, "cevapdosyaurl": None,
        }
        print(f"\nTalep {talep_no}", flush=True)
        for name, value in fields.items():
            print(f"  {name}: {value}", flush=True)
        self.send_json(200, {"TalepNo": talep_no})


class DemoServer(ThreadingHTTPServer):
    request_queue_size = 64


print("http://127.0.0.1:8190", flush=True)
DemoServer(("127.0.0.1", 8190), Demo).serve_forever()
