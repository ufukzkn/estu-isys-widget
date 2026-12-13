"""Run with python check.py while serve.py is active."""
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
import os

out = Path("output/playwright")
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH"))
    page = browser.new_page()
    page.set_default_timeout(5500)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("response", lambda r: errors.append(f"{r.status} {r.url}")
            if r.status >= 400 and r.url.startswith("http://127.0.0.1:8190/") else None)
    page.on("requestfailed", lambda r: errors.append(f"{r.failure} {r.url}")
            if r.url.startswith("http://127.0.0.1:8190/") and r.failure != "net::ERR_ABORTED" else None)
    page.goto("http://127.0.0.1:8190/")
    cards = page.locator("section")
    assert cards.count() == 5
    for card in cards.all():
        links = card.locator("a").evaluate_all("links => links.map(a => a.href)")
        assert len(links) == 4
        assert links[2:] == [url + "?widget=chat" for url in links[:2]]
        assert links[0].endswith("duyuru-1.html") and links[1].endswith("duyuru-2.html")
    for file in Path("demo").glob("*/*.html"):
        home = file.stem=="index"
        page.set_viewport_size(dict(width=1366 if home else 360,height=768))
        page.goto("http://127.0.0.1:8190/"+file.as_posix(),wait_until="domcontentloaded")
        page.locator("estu-isys #open").wait_for()
        if home:
            page.wait_for_timeout(950)
            page.screenshot(path=out/(file.parent.name+".png"),timeout=10000)
            assert page.locator('a[href="duyuru-1.html"]').count()
        page.locator("estu-isys #open").click()
        dialog = page.locator("estu-isys dialog")
        assert dialog.evaluate("d=>d.scrollWidth<=d.clientWidth")
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        expect(page.locator("estu-isys #open")).to_be_focused()
        print(file,flush=True)
    page.set_viewport_size(dict(width=360,height=740))
    page.goto("http://127.0.0.1:8190/demo/oidb/duyuru-1.html?test=1#test")
    expected = page.locator("script[data-source]").get_attribute("data-source")
    page.get_by_role("button", name="Erişilebilirlik seçenekleri (yerel demo)").click()
    page.get_by_text("Kontrast",exact=True).click()
    page.keyboard.press("Escape")
    page.evaluate("document.addEventListener('isys-demo', e=>window.testData=Object.fromEntries(e.detail.data))")
    w=page.locator("estu-isys")
    w.locator("#open").click()
    page.screenshot(path=out/"mobile.png")
    for name in ["type","BirimID","KonuID"]:
        w.locator('[name='+name+']').select_option(index=1)
    w.locator("textarea").fill("Demo")
    w.locator("#next").click()
    w.locator("[name=KullaniciTipiID]").select_option(index=1)
    for name,value in zip(["Adi","Soyadi","Eposta","Telefon"],["Test","Demo","demo@example.org","05000000000"]):
        w.locator("[name=TalepKisi"+name+"]").fill(value)
    w.locator("#next").click()
    assert "DEMO-" in w.locator("#message").inner_text()
    assert page.evaluate("""expected => testData.pageTitle === document.title
        && testData.pageUrl === expected && testData.Aciklama === 'Demo'
        && testData.site === 'Öğrenci İşleri Daire Başkanlığı'
        && testData.browser === 'Chrome' && testData.deviceType === 'Bilgisayar'
        && ['Windows', 'macOS', 'Linux'].includes(testData.operatingSystem)
        && !('userAgent' in testData)""", expected)
    print("PASS: klasik form")

    def click_next():
        w.locator("#next").click()

    def choose_route():
        w.locator("[name=BirimID]").select_option(index=1)
        w.locator("[name=KonuID]").select_option(index=1)

    def fill_contact():
        w.locator("[name=KullaniciTipiID]").select_option(index=1)
        for name, value in zip(
            ["Adi", "Soyadi", "Eposta", "Telefon"],
            ["Test", "Demo", "demo@example.org", "05000000000"],
        ):
            w.locator(f"[name=TalepKisi{name}]").fill(value)

    page.goto("http://127.0.0.1:8190/demo/ceng/duyuru-1.html?widget=chat#test")
    source = page.locator("script[data-source]").get_attribute("data-source")
    page.evaluate("""document.addEventListener('isys-demo', ({detail}) => {
        window.testData = Object.fromEntries(detail.data);
        window.attachment = detail.data.get('dosyaurl')?.name;
    })""")
    w.locator("#open").click()
    expect(w.locator("#title")).to_have_text("Alternatif versiyon*")
    expect(w.locator("#source")).to_be_hidden()
    expect(w.locator("#notice")).to_be_hidden()
    expect(w.locator("legend .required")).to_have_css("display", "inline")
    click_next()
    expect(w.locator("#title")).to_have_text("Alternatif versiyon*")
    expect(w.locator("#error")).to_have_text("Bir talep türü seçin.")
    page.screenshot(path=out/"chat-mobile.png")
    w.get_by_text("Öneri", exact=True).click()
    click_next()
    click_next()
    expect(w.locator("#title")).to_have_text("Birim ve konu")
    expect(w.locator("#error")).to_have_text("Talebi ileteceğiniz birimi seçin.")
    choose_route()
    click_next()
    w.locator("textarea").fill("Sohbet akışı denemesi")
    w.locator("[type=file]").set_input_files({
        "name":"buyuk.txt", "mimeType":"text/plain", "buffer":b"x" * (5 * 1024 * 1024 + 1),
    })
    click_next()
    expect(w.locator("#title")).to_have_text("Talep açıklaması")
    expect(w.locator("#error")).to_have_text("En fazla 5 MB seçin.")
    w.locator("[type=file]").set_input_files({
        "name":"ornek.txt", "mimeType":"text/plain", "buffer":b"demo",
    })
    w.locator("#back").click()
    w.locator("#back").click()
    expect(w.get_by_role("radio", name="Öneri")).to_be_checked()
    click_next()
    assert w.locator("[name=BirimID]").input_value()
    click_next()
    page.keyboard.press("Escape")
    expect(w.locator("dialog")).to_be_hidden()
    w.locator("#open").click()
    expect(w.locator("textarea")).to_have_value("Sohbet akışı denemesi")
    click_next()
    fill_contact()
    w.locator("[name=TalepKisiEposta]").fill("eksik")
    click_next()
    expect(w.locator("#error")).to_contain_text("Örnek: ad@ornek.com")
    w.locator("[name=TalepKisiEposta]").fill("demo@example.org")
    w.locator("[name=TalepKisiTelefon]").fill("123")
    click_next()
    expect(w.locator("#error")).to_contain_text("0 ile birlikte 11 rakam")
    expect(w.locator("[name=TalepKisiTelefon]")).to_be_focused()
    phone = w.locator("[name=TalepKisiTelefon]")
    phone.fill("+90 (532) 123-45-67")
    expect(phone).to_have_value("0 532 123 45 67")
    phone.fill("")
    phone.press_sequentially("5321234567")
    expect(phone).to_have_value("0 532 123 45 67")
    click_next()
    expect(w.locator("#message")).to_contain_text("DEMO-")
    assert page.evaluate("""source => testData.pageUrl === source
        && testData.pageTitle === document.title && testData.site === 'Bilgisayar Mühendisliği'
        && testData.TalepKisiTelefon === '05321234567' && testData.type === 'Öneri' && testData.BirimID && testData.KonuID
        && testData.Aciklama === 'Sohbet akışı denemesi'
        && testData.browser === 'Chrome' && attachment === 'ornek.txt'""", source)
    w.locator("#done").click()
    expect(w.locator("dialog")).to_be_hidden()
    w.locator("#open").click()
    expect(w.get_by_role("radio", name="Öneri")).not_to_be_checked()
    assert not errors, errors
    print("PASS: mobil sohbet, doğrulama, ek, taslak, kaynak bilgisi")

    # A stub endpoint verifies the production embed and retry without contacting ESTÜ.
    page.set_viewport_size(dict(width=1366, height=768))
    requests = []
    pending_routes = []
    def handle_submission(route):
        requests.append(route.request.post_data_buffer)
        pending_routes.append(route)

    page.route("**/test-submit", handle_submission)
    page.route("**/test-embed", lambda route: route.fulfill(content_type="text/html; charset=utf-8", body="""
        <title>Deneme yerleştirmesi</title><body>
        <script defer src="/widget.js" data-flow="chat" data-site="Deneme"
                data-endpoint="/test-submit"></script>
        </body>
    """))
    page.goto("http://127.0.0.1:8190/test-embed")
    w.locator("#open").click()
    w.get_by_text("İstek", exact=True).click()
    click_next()
    choose_route()
    click_next()
    w.locator("textarea").fill("Yeniden deneme")
    click_next()
    fill_contact()
    with page.expect_request("**/test-submit"):
        click_next()
    expect(w.locator("#pending")).to_contain_text("gönderiliyor")
    page.keyboard.press("Escape")
    expect(w.locator("dialog")).to_be_hidden()
    w.locator("#open").click()
    expect(w.locator("#pending")).to_be_visible()
    expect(w.locator("#next")).to_be_disabled()
    page.keyboard.press("Escape")
    pending_routes.pop(0).fulfill(status=503, json={})
    expect(w.locator("#pending")).to_be_empty()
    w.locator("#open").click()
    expect(w.locator("#error")).to_contain_text("Gönderim doğrulanamadı")
    expect(w.locator("[name=TalepKisiEposta]")).to_have_value("demo@example.org")
    with page.expect_request("**/test-submit"):
        click_next()
    page.keyboard.press("Escape")
    expect(w.locator("dialog")).to_be_hidden()
    pending_routes.pop(0).fulfill(status=200, json={"id":"TEST-42"})
    expect(w.locator("#pending")).to_be_empty()
    w.locator("#open").click()
    expect(w.locator("#message")).to_contain_text("TEST-42")
    expect(w.locator("#done")).to_be_focused()
    assert len(requests) == 2
    assert all(b'http://127.0.0.1:8190/test-embed' in body
               and b'Yeniden deneme' in body and b'name="dosyaurl"' not in body
               for body in requests)
    assert all("503 http://127.0.0.1:8190/test-submit" == error for error in errors), errors
    print("PASS: kapatıp açma, bekleyen gönderim, hata, yeniden deneme ve sonuç")
    browser.close()
