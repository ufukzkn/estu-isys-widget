"""API and security checks. Needs two running copies of the API on the test database:

  8191: ASPNETCORE_ENVIRONMENT=Development, ISYS_LIMIT_POST=1000, ISYS_LIMIT_QUERY=1000
  8192: ASPNETCORE_ENVIRONMENT=Production, default limits, ISYS_DB_TRUST_CERTIFICATE=true
"""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
import os

DEV, PROD = "http://127.0.0.1:8191/api/talep", "http://127.0.0.1:8192/api/talep"
CENG = "https://ceng.eskisehir.edu.tr"
FORM = dict(TalepTipiID="4", BirimID="5", KonuID="15", KullaniciTipiID="6", Aciklama="Güvenlik denemesi ğüşıöç",
            TalepKisiAdi="Test", TalepKisiSoyadi="Kişi", TalepKisiEposta="test@example.org",
            TalepKisiTelefon="05321234567", WidgetKodu="ceng")
passed = 0


def check(name, ok, info=""):
    global passed
    assert ok, f"{name}: {info}"
    passed += 1
    print("PASS:", name, flush=True)


with sync_playwright() as p:
    http = p.request.new_context()

    def post(url=DEV, origin=CENG, file=None, **changes):
        form = {**FORM, **changes}
        if file:
            form["dosyaurl"] = dict(name=file[0], mimeType="application/octet-stream", buffer=file[1])
        return http.post(url, multipart=form, headers={"Origin": origin} if origin else {})

    # Contract
    lists = http.get(DEV + "/secenekler").json()
    check("listeler", [len(lists[t]) for t in ["TalepTipis", "Birimlers", "Konus", "KullaniciTipis"]] == [5, 21, 16, 7])
    answer = post()
    number = answer.json()["TalepNo"]
    row = http.get(f"{DEV}/{number.lower()}").json()
    check("talep kaydı ve sorgu", row["Aciklama"] == FORM["Aciklama"] and row["DurumAdi"] == "Alındı", row)
    check("sorguda iletişim bilgisi yok", not any(v in str(row) for v in ["example.org", "0532", "Kişi"]), row)
    check("bilinmeyen numara 404", http.get(DEV + "/YOKBOYLE").status == 404)

    # Who may call
    check("izinli site CORS başlığı alır", answer.headers.get("access-control-allow-origin") == CENG)
    for origin in ["https://example.org", "http://ceng.eskisehir.edu.tr", "https://ceng.eskisehir.edu.tr.example.org",
                   "https://ceng.eskisehir.edu.tr:8443", "null", None]:
        r = post(origin=origin)
        check(f"gönderim reddedilir: {origin}", r.status == 403 and "access-control-allow-origin" not in r.headers, r.status)
    check("üretimde localhost reddedilir", post(PROD, "http://localhost:8190").status == 403)
    get = lambda code, origin: http.get(f"{DEV}/widget/{code}", headers={"Origin": origin}).status
    check("widget yalnızca kendi sitesinde", (get("ceng", CENG), get("ceng", "https://mf.eskisehir.edu.tr")) == (200, 404))
    check("pasif widget 404", get("eski-ornek", CENG) == 404)

    # Input
    for name, change in {"eksik alan": dict(TalepKisiAdi=" "), "sayı olmayan birim": dict(BirimID="5 OR 1=1"),
                         "olmayan birim": dict(BirimID="9999"), "uzun açıklama": dict(Aciklama="x" * 4001),
                         "hatalı e-posta": dict(TalepKisiEposta="eksik"), "hatalı telefon": dict(TalepKisiTelefon="123")}.items():
        r = post(**change)
        check(name + " 400", r.status == 400 and r.json()["Mesaj"], r.status)
    text = "'); DROP TABLE TalepKaynaklari; --<script>alert(1)</script>"
    number = post(Aciklama=text).json()["TalepNo"]
    check("SQL metni düz metin olarak saklanır", http.get(f"{DEV}/{number}").json()["Aciklama"] == text)
    check("sorguda SQL metni 404", http.get(DEV + "/x'%20OR%20'1'='1").status == 404)

    # Attachments
    for name, data in {"belge.pdf": b"%PDF-1.7 x", "resim.png": b"\x89PNG\r\n\x1a\n", "not.txt": "ek ğ".encode()}.items():
        r = post(file=(name, data))
        check("kabul: " + name, r.ok and http.get(f"{DEV}/{r.json()['TalepNo']}").json()["dosyaurl"] == name, r.status)
    for name, data in {"program.exe": b"MZ\x90\x00", "sahte.pdf": b"MZ\x90\x00", "sayfa.html": b"<script>",
                       "sahte.txt": b"MZ\x90\x00", "uzantisiz": b"abc"}.items():
        r = post(file=(name, data))
        check("ret: " + name, r.status == 400 and "dosya türü" in r.json()["Mesaj"], r.status)
    r = post(file=("..\\..\\kotu.txt", b"ek"))
    check("dosya adındaki yol atılır", http.get(f"{DEV}/{r.json()['TalepNo']}").json()["dosyaurl"] == "kotu.txt")
    check("5 MB üstü dosya 400", post(file=("a.txt", b"x" * (5 * 1024 * 1024 + 1))).status == 400)
    # Kestrel may answer 413 or drop the connection while the body is still being sent.
    try:
        status = post(file=("a.txt", b"x" * (7 * 1024 * 1024))).status
    except Exception:
        status = "bağlantı kesildi"
    check("6 MB üstü istek kesilir", status in (413, "bağlantı kesildi"), status)

    # The widget itself on a unit's address, talking to the API on another one.
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH"), args=[
        "--no-proxy-server", "--disable-features=LocalNetworkAccessChecks"])
    widget = Path("widget.js").read_text(encoding="utf-8")

    def open_page(site):
        page = browser.new_page()
        page.set_default_timeout(5000)
        body = f'<title>Deneme</title><body><script src="/widget.js" data-endpoint="{PROD}" data-widget="ceng"></script></body>'
        page.route(site + "/**", lambda route: route.fulfill(content_type="text/javascript; charset=utf-8", body=widget)
                   if route.request.url.endswith("widget.js") else
                   route.fulfill(content_type="text/html; charset=utf-8", body=body))
        page.goto(site + "/deneme")
        return page

    page = open_page(CENG)
    w = page.locator("estu-isys")
    w.locator("#open").click()
    w.get_by_text("Öneri", exact=True).click()
    w.locator("[name=KonuID]").select_option(label="Ulaşım")
    w.locator("textarea").fill("Birim sitesinden\nAPI'ye")
    w.locator("[type=file]").set_input_files(dict(name="sahte.pdf", mimeType="application/pdf", buffer=b"MZ"))
    w.locator("#next").click()
    w.locator("[name=KullaniciTipiID]").select_option(label="Öğrenci")
    for name, value in dict(Adi="Test", Soyadi="Kişi", Eposta="test@example.org", Telefon="05321234567").items():
        w.locator(f"[name=TalepKisi{name}]").fill(value)
    w.locator("#next").click()
    expect(w.locator("#request-error")).to_contain_text("Bu dosya türü kabul edilmiyor")
    check("widget sunucunun açıklamasını gösterir", True)
    w.locator("#back").click()
    w.locator("[type=file]").set_input_files([])
    w.locator("#next").click()
    w.locator("#next").click()
    expect(w.locator("#title")).to_have_text("Talebiniz alındı")
    check("farklı alan adından talep gönderilir", True)
    page = open_page("https://example.org")
    page.wait_for_timeout(1500)
    check("yabancı sitede widget açılmaz", page.locator("estu-isys").count() == 0)
    browser.close()

    # Limits, last because they use up this minute's allowance on 8192.
    codes = [post(PROD).status for _ in range(12)]
    check("dakikada 10 gönderimden sonra 429", codes.count(200) <= 10 and codes[-1] == 429, codes)
    codes = [http.get(f"{PROD}/{i:08X}").status for i in range(32)]
    check("dakikada 30 sorgudan sonra 429", codes[0] == 404 and codes[-1] == 429, codes)
    print(f"{passed} denetim geçti")
