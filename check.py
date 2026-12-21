"""Run with python check.py while serve.py is active."""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
import os
import re

BASE = "http://127.0.0.1:8190"
out = Path("output/playwright")
out.mkdir(exist_ok=True, parents=True)

with sync_playwright() as p:
    # The server is local, so a system proxy must not sit in between.
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH"), args=["--no-proxy-server"])
    page = browser.new_page()
    page.set_default_timeout(5500)
    # The copied pages still load web fonts from the internet, which can be slow.
    page.set_default_navigation_timeout(30000)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}")
            if r.status >= 400 and r.url.startswith(BASE) else None)
    page.on("requestfailed", lambda r: errors.append(f"{r.failure} {r.url}")
            if r.url.startswith(BASE) and r.failure != "net::ERR_ABORTED" else None)

    page.goto(BASE + "/")
    cards = page.locator(".unit")
    assert cards.count() == 6
    hrefs = lambda: page.locator(".page").evaluate_all("links => links.map(a => a.href)")
    assert all(h.endswith(("/index.html", "/duyuru-1.html")) for h in hrefs()) and len(hrefs()) == 12
    page.locator("#chat").check()
    assert all(h.endswith("?gorunum=sohbet") for h in hrefs())
    assert page.url.endswith("/?gorunum=sohbet")
    page.screenshot(path=out/"index.png", full_page=True)
    page.reload()
    assert all(h.endswith("?gorunum=sohbet") for h in hrefs())
    page.locator("#chat").uncheck()
    assert not any("?" in h for h in hrefs())

    w = page.locator("estu-isys")
    for file in Path("demo").glob("*/*.html"):
        home = file.stem == "index"
        page.set_viewport_size(dict(width=1366 if home else 360, height=768))
        page.goto(f"{BASE}/{file.as_posix()}", wait_until="domcontentloaded")
        w.locator("#open").wait_for()
        assert not page.locator('script[src*="access"]').count()
        expect(page.locator("estu-demo-nav a").first).to_have_attribute("href", "/")
        if home:
            page.wait_for_timeout(950)
            page.screenshot(path=out/(file.parent.name + ".png"), timeout=10000)
            assert page.locator('a[href="duyuru-1.html"]').count()
        w.locator("#open").click()
        dialog = w.locator("dialog")
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(w.locator("#open")).to_be_focused()
        print(file, flush=True)
    assert not errors, errors

    def next_step():
        w.locator("#next").click()

    def fill_request(text):
        w.get_by_text("Öneri", exact=True).click()
        w.locator("[name=BirimID]").select_option(label="Mühendislik Fakültesi")
        w.locator("[name=KonuID]").select_option(label="Ulaşım")
        w.locator("textarea").fill(text)

    def fill_contact():
        w.locator("[name=KullaniciTipiID]").select_option(label="Öğrenci")
        for name, value in zip(["Adi", "Soyadi", "Eposta", "Telefon"],
                               ["Test", "Kişi", "test@example.org", "05321234567"]):
            w.locator(f"[name=TalepKisi{name}]").fill(value)

    # Mobile: validation, draft, attachment and a submission to the local API.
    page.set_viewport_size(dict(width=360, height=740))
    page.goto(BASE + "/demo/ceng/duyuru-1.html?test=1#test")
    canonical = page.locator("link[rel=canonical]").get_attribute("href")
    # Chromium hides multipart bodies with files from Playwright, so record the FormData itself.
    page.evaluate("""() => {
        const send = window.fetch;
        window.fetch = (url, options) => {
            if (options?.body) window.sent = Object.fromEntries([...options.body].map(([k, v]) => [k, v.name ?? v]));
            return send(url, options);
        };
    }""")
    w.locator("#open").click()
    expect(w.locator("#title")).to_have_text("Talebiniz")
    expect(w.locator("[name=BirimID]")).to_have_value("5")
    assert "demo" not in w.locator("dialog").inner_text().lower()
    page.screenshot(path=out/"mobile.png")
    next_step()
    expect(w.locator("#request-error")).to_have_text("Bir talep türü seçin.")
    w.get_by_text("Öneri", exact=True).click()
    next_step()
    expect(w.locator("#request-error")).to_have_text("Bir konu seçin.")
    expect(w.locator("[name=KonuID]")).to_be_focused()
    fill_request("Ring seferleri hakkında")
    w.locator("[type=file]").set_input_files(
        {"name": "buyuk.txt", "mimeType": "text/plain", "buffer": b"x" * (5 * 1024 * 1024 + 1)})
    next_step()
    expect(w.locator("#request-error")).to_have_text("Dosya en fazla 5 MB olabilir.")
    w.locator("[type=file]").set_input_files(
        {"name": "ornek.txt", "mimeType": "text/plain", "buffer": b"ek"})
    next_step()
    expect(w.locator("#title")).to_have_text("İletişim bilgileri")
    expect(w.locator("#summary")).to_have_text("Öneri · Mühendislik Fakültesi · Ulaşım")
    expect(w.get_by_role("link", name="KVKK aydınlatma metni")).to_have_attribute(
        "href", "https://www.eskisehir.edu.tr/tr/Icerik/Detay/kvkk")
    w.locator("#back").click()
    expect(w.get_by_role("radio", name="Öneri")).to_be_checked()
    next_step()
    page.keyboard.press("Escape")
    w.locator("#open").click()
    expect(w.locator("#title")).to_have_text("İletişim bilgileri")
    fill_contact()
    w.locator("[name=TalepKisiEposta]").fill("eksik")
    next_step()
    expect(w.locator("#request-error")).to_contain_text("Örnek: ad@ornek.com")
    w.locator("[name=TalepKisiEposta]").fill("test@example.org")
    phone = w.locator("[name=TalepKisiTelefon]")
    phone.fill("123")
    next_step()
    expect(w.locator("#request-error")).to_contain_text("0 ile birlikte 11 rakam")
    expect(phone).to_be_focused()
    # A twelfth digit stays visible, so the error matches what is on screen.
    phone.fill("")
    phone.press_sequentially("048451552633")
    expect(phone).to_have_value("0 484 515 52 63 3")
    next_step()
    expect(w.locator("#request-error")).to_contain_text("0 ile birlikte 11 rakam")
    phone.press("Backspace")
    expect(phone).to_have_value("0 484 515 52 63")
    expect(w.locator("#request-error")).to_be_empty()
    assert phone.evaluate("p => p.validity.valid")
    # +90 and 0090 are left as typed until the field is left.
    for typed in ["+90 532 123 45 67", "+90 (532) 123-45-67", "0090 5321234567", "905321234567"]:
        phone.fill("")
        phone.press_sequentially(typed)
        phone.press("Tab")
        expect(phone).to_have_value("0 532 123 45 67")
        assert phone.evaluate("p => p.validity.valid"), typed
    phone.fill("")
    phone.press_sequentially("5321234567")
    expect(phone).to_have_value("0 532 123 45 67")
    page.screenshot(path=out/"mobile-contact.png")
    next_step()
    expect(w.locator("#title")).to_have_text("Talebiniz alındı")
    number = w.locator("output").text_content()
    assert len(number) == 8, number
    expect(w.locator("#result")).to_contain_text("Talep sorgula")
    page.screenshot(path=out/"mobile-result.png")
    sent = page.evaluate("window.sent")
    expected = dict(TalepTipiID="4", BirimID="5", WidgetKodu="ceng", Aciklama="Ring seferleri hakkında",
                    TalepKisiTelefon="05321234567", dosyaurl="ornek.txt",
                    site="Bilgisayar Mühendisliği", pageUrl=canonical,
                    browser="Chrome", deviceType="Bilgisayar")
    assert all(sent.get(k) == v for k, v in expected.items()), sent
    assert sent["pageTitle"] and sent["operatingSystem"] != "Bilinmiyor", sent
    w.locator("#done").click()
    expect(w.locator("dialog")).to_be_hidden()
    w.locator("#open").click()
    expect(w.get_by_role("radio", name="Öneri")).not_to_be_checked()
    expect(w.locator("[name=BirimID]")).to_have_value("5")
    page.keyboard.press("Escape")
    assert not errors, errors
    print("PASS: mobil akış, doğrulama, ek, taslak ve gönderim", flush=True)

    # Status query: from the result screen, after a reload, and for an unknown number.
    page.reload()
    w.locator("#open").click()
    w.get_by_role("button", name="Talep sorgula").click()
    expect(w.locator("#title")).to_have_text("Talep sorgula")
    expect(w.locator("[name=TalepNo]")).to_have_value(number)
    w.locator("#query").click()
    expect(w.locator("#status-durum")).to_have_text("Alındı")
    expect(w.locator("#status-tur")).to_have_text("Öneri")
    expect(w.locator("#status-durum-aciklama")).to_contain_text("bekliyor")
    expect(w.locator("#status-islem")).to_be_hidden()
    expect(w.locator("#status-cevap-dosya")).to_be_hidden()
    expect(w.locator("#status-birim")).to_have_text("Mühendislik Fakültesi")
    expect(w.locator("#status-konu")).to_have_text("Ulaşım")
    detail = w.locator("#detail")
    expect(w.locator("#status-aciklama")).to_be_hidden()
    detail.locator("summary").click()
    expect(w.locator("#status-aciklama")).to_have_text("Ring seferleri hakkında")
    expect(w.locator("#status-dosya")).to_have_text("Ek: ornek.txt")
    assert "test@example.org" not in detail.inner_text() + w.locator("#status").inner_text()
    page.screenshot(path=out/"mobile-status.png")
    w.locator("[name=TalepNo]").fill("YOKBOYLE")
    w.locator("#query").click()
    expect(w.locator("#lookup-error")).to_contain_text("bulunamadı")
    expect(w.locator("#status")).to_be_hidden()
    expect(detail).to_be_hidden()
    w.locator("[name=TalepNo]").fill("")
    w.locator("#query").click()
    expect(w.locator("#lookup-error")).to_have_text("Talep numaranızı yazın.")
    w.get_by_role("button", name="Yeni talep").click()
    expect(w.locator("#title")).to_have_text("Talebiniz")
    page.keyboard.press("Escape")
    assert errors == [f"404 {BASE}/api/talep/YOKBOYLE"], errors
    errors.clear()
    print("PASS: talep sorgulama", flush=True)

    # Chat layout: the same fields asked one by one, answers kept as bubbles.
    page.goto(BASE + "/demo/oidb/duyuru-2.html?gorunum=sohbet")
    assert page.locator('a[href="duyuru-1.html?gorunum=sohbet"]').count()
    assert page.locator('a[href="index.html?gorunum=sohbet"]').count()
    nav = page.locator("estu-demo-nav")
    expect(nav.get_by_role("link", name="← Örnekler")).to_have_attribute("href", "/?gorunum=sohbet")
    w.locator("#open").click()
    expect(w.locator("dialog")).to_have_class("chat")
    expect(w.locator("legend")).to_contain_text("Ne iletmek istersiniz?")
    next_step()
    expect(w.locator("#request-error")).to_have_text("Bir talep türü seçin.")
    w.get_by_text("Şikayet", exact=True).click()
    next_step()
    expect(w.locator("#title")).to_have_text("Birim ve konu")
    expect(w.locator("#history .reply")).to_have_text(["Şikayet"])
    expect(w.locator("[name=BirimID]")).to_have_value("17")
    w.locator("[name=KonuID]").select_option(label="Temizlik")
    next_step()
    w.locator("textarea").fill("Kantin masaları silinmiyor.")
    next_step()
    expect(w.locator("#history .reply")).to_have_text(["Şikayet",
        "Genel Sekreterlik( Hukuk Müşavirliği / Daire Başkanlığı / Döner Sermaye İşletme Müdürülüğü ) · Temizlik",
        "Kantin masaları silinmiyor."])
    expect(w.locator("#title")).to_have_text("İletişim bilgileri")
    page.screenshot(path=out/"mobile-chat.png")
    w.locator("#back").click()
    expect(w.locator("textarea")).to_have_value("Kantin masaları silinmiyor.")
    expect(w.locator("#history .reply")).to_have_count(2)
    next_step()
    fill_contact()
    next_step()
    expect(w.locator("output")).to_have_text(re.compile(r"^[0-9A-F]{8}$"))
    w.locator("#check").click()
    expect(w.locator("#status-tur")).to_have_text("Şikayet")
    w.get_by_role("button", name="Yeni talep").click()
    expect(w.locator("#history")).to_be_empty()
    expect(w.locator("#title")).to_have_text("Talep türü")
    page.keyboard.press("Escape")
    assert not errors, errors
    print("PASS: sohbet görünümü", flush=True)

    # Widgets table: the row sets the position; a passive row, an unknown code or another
    # site's page gets no widget.
    page.set_viewport_size(dict(width=1366, height=768))
    for site, side in [("uib", "right"), ("ydyo", "left")]:
        page.goto(f"{BASE}/demo/{site}/index.html", wait_until="domcontentloaded")
        box = w.locator("#open").bounding_box()
        assert abs(box["y"] + box["height"] / 2 - 384) < 2, box
        assert (box["x"] > 1200) if side == "right" else (box["x"] < 100), box
        w.locator("#open").click()
        panel = w.locator("dialog").bounding_box()
        assert (panel["x"] > 600) if side == "right" else (panel["x"] < 100), panel
        page.keyboard.press("Escape")
    expect(w.locator("[name=BirimID]")).to_have_value("18")
    for code in ["eski-ornek", "yok-boyle"]:
        body = f'<body><script src="/widget.js" data-endpoint="/api/talep" data-widget="{code}"></script></body>'
        page.route(f"**/test-{code}", lambda route, _, body=body: route.fulfill(
            content_type="text/html; charset=utf-8", body=body))
        page.goto(f"{BASE}/test-{code}")
        page.wait_for_load_state("networkidle")
        assert not page.locator("estu-isys").count()
    assert errors == [f"404 {BASE}/api/talep/widget/eski-ornek", f"404 {BASE}/api/talep/widget/yok-boyle"], errors
    errors.clear()
    assert page.request.get(BASE + "/api/talep/widget/ceng").ok
    assert page.request.get(BASE + "/api/talep/widget/ceng", headers={"Origin": "https://example.org"}).status == 404
    assert page.request.get(BASE + "/api/talep/widget/ceng",
                            headers={"Origin": "https://ceng.eskisehir.edu.tr"}).ok
    print("PASS: Widgets tablosu ve konum", flush=True)

    # Main site: the widget button matches UserWay's and stands right above it.
    page.set_viewport_size(dict(width=1366, height=768))
    page.goto(BASE + "/demo/www/index.html")
    try:
        page.locator(".userway_buttons_wrapper").wait_for(state="attached", timeout=20000)
        expect(page.locator("estu-isys[data-userway]")).to_have_count(1, timeout=10000)
        pair = page.evaluate("""() => {
            const o = document.querySelector('estu-isys').shadowRoot.querySelector('#open').getBoundingClientRect();
            const u = [...document.querySelectorAll('.userway_buttons_wrapper *')].map(e => e.getBoundingClientRect())
                .filter(r => r.width === o.width && r.height === o.height)[0];
            return {size: o.width, center: Math.abs((o.x + o.width / 2) - (u.x + u.width / 2)), gap: u.y - o.bottom};
        }""")
        assert pair["center"] < 1 and abs(pair["gap"] - 12) < 1, pair
        page.screenshot(path=out/"www-userway.png")
        print("PASS: UserWay hizası", pair, flush=True)
    except Exception as error:
        # UserWay comes from the internet; without it the plain button is used.
        print("ATLANDI: UserWay yüklenmedi", str(error)[:120], flush=True)
    assert not errors, errors

    # Desktop: a failing then succeeding API, with the panel closed while waiting.
    page.set_viewport_size(dict(width=1366, height=768))
    pending = []
    page.route("**/test-submit", lambda route: pending.append(route))
    # The lists fail once, then come from the local API.
    lists = []
    page.route("**/test-submit/secenekler", lambda route: route.fulfill(status=503, json={})
               if not lists.append(route) and len(lists) == 1
               else route.fulfill(response=route.fetch(url=BASE + "/api/talep/secenekler")))
    page.route("**/test-embed", lambda route: route.fulfill(
        content_type="text/html; charset=utf-8",
        body='<title>Deneme</title><body><script defer src="/widget.js" '
             'data-site="Deneme" data-endpoint="/test-submit"></script></body>'))
    page.goto(BASE + "/test-embed")
    w.locator("#open").click()
    expect(w.locator("#request-error")).to_contain_text("seçenekleri yüklenemedi")
    expect(w.locator("[name=KonuID] option")).to_have_text(["Yükleniyor…"])
    next_step()
    expect(w.locator("#request-error")).to_have_text("Bir talep türü seçin.")
    expect(w.locator("[name=KonuID] option").last).to_have_text("Diğer")
    fill_request("Yeniden deneme")
    next_step()
    fill_contact()
    with page.expect_request("**/test-submit"):
        next_step()
    expect(w.locator("#pending")).to_contain_text("gönderiliyor")
    page.keyboard.press("Escape")
    w.locator("#open").click()
    expect(w.locator("#next")).to_be_disabled()
    page.keyboard.press("Escape")
    pending.pop(0).fulfill(status=503, json={})
    expect(w.locator("#pending")).to_be_empty()
    w.locator("#open").click()
    expect(w.locator("#request-error")).to_contain_text("Talep gönderilemedi")
    expect(w.locator("[name=TalepKisiEposta]")).to_have_value("test@example.org")
    with page.expect_request("**/test-submit") as request:
        next_step()
    assert b"http://127.0.0.1:8190/test-embed" in request.value.post_data_buffer
    pending.pop(0).fulfill(status=200, json={"TalepNo": "TEST-42"})
    expect(w.locator("output")).to_have_text("TEST-42")
    expect(w.locator("#done")).to_be_focused()
    page.route("**/test-submit/TEST-42", lambda route: route.fulfill(json={
        "TalepNo": "TEST-42", "DurumAdi": "Sonuçlandı", "DurumAciklama": None,
        "TalepTipiAdi": "Öneri", "BirimAdi": "Mühendislik Fakültesi", "KonuAdi": "Ulaşım",
        "TalepTarihi": "2026-12-13T10:00:00Z", "TalepIslemeAlinmaTarihi": "2026-12-14T09:00:00Z",
        "TalepSonlanmaTarihi": "2026-12-15T16:30:00Z", "CevapAciklama": "Ring saatleri güncellendi.",
        "cevapdosyaurl": "/dosyalar/ring.pdf", "Aciklama": "Yeniden deneme", "dosyaurl": None}))
    w.locator("#check").click()
    expect(w.locator("#status-yanit")).to_have_text("Ring saatleri güncellendi.")
    expect(w.locator("#status-sonuc")).to_contain_text("15 Aralık 2026")
    expect(w.locator("#status-durum-aciklama")).to_be_hidden()
    expect(w.locator("#status-cevap-dosya")).to_have_attribute("href", BASE + "/dosyalar/ring.pdf")
    w.locator("#detail summary").click()
    expect(w.locator("#status-aciklama")).to_have_text("Yeniden deneme")
    expect(w.locator("#status-dosya")).to_be_hidden()
    expect(w.locator("[name=TalepNo]")).to_have_value("TEST-42")
    assert errors == ["503 http://127.0.0.1:8190/test-submit/secenekler",
                      "503 http://127.0.0.1:8190/test-submit"], errors
    errors.clear()

    # A page without data-endpoint gets no widget.
    page.route("**/no-endpoint", lambda route: route.fulfill(
        content_type="text/html; charset=utf-8",
        body='<body><script src="/widget.js"></script></body>'))
    page.goto(BASE + "/no-endpoint")
    page.wait_for_load_state()
    assert not page.locator("estu-isys").count()
    print("PASS: hata, yeniden deneme, eksik yapılandırma", flush=True)

    # Install code generator: presets, the Widgets row, the short code and the live preview.
    page.goto(BASE + "/kurulum.html")
    code, sql = page.locator("#code"), page.locator("#sql")
    expect(code).to_contain_text('data-widget="mf"')
    expect(code).not_to_contain_text("data-birim")
    expect(sql).to_contain_text("VALUES (N'mf', 5, N'Mühendislik Fakültesi', N'mf.eskisehir.edu.tr', "
                                "N'sag-alt', N'form', NULL, NULL, 1);")
    expect(page.locator("[name=birim] option")).to_have_count(22)
    page.locator("#preset").select_option("oidb")
    expect(sql).to_contain_text("N'oidb', 17,")
    expect(sql).to_contain_text("kvkk-2")
    w.locator("#open").click()
    expect(w.locator("[name=BirimID]")).to_have_value("17")
    expect(w.locator("a", has_text="KVKK aydınlatma metni")).to_have_attribute(
        "href", "https://oidb.eskisehir.edu.tr/tr/Icerik/Detay/kvkk-2")
    page.keyboard.press("Escape")
    page.locator("[name=gorunum]").select_option("sohbet")
    page.locator("[name=konum]").select_option("sol-alt")
    expect(sql).to_contain_text("N'sol-alt', N'sohbet'")
    expect(page.locator("#preset")).to_have_value("")
    expect(w.locator("dialog")).to_have_class("chat")
    expect(page.locator("estu-isys")).to_have_attribute("data-konum", "sol-alt")
    page.locator("[name=site]").fill("D'birim")
    expect(sql).to_contain_text("N'D''birim'")
    page.screenshot(path=out/"kurulum.png", full_page=True)
    assert not errors, errors
    print("PASS: kurulum kodu", flush=True)
    browser.close()
