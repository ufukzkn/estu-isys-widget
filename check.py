"""Run with python check.py while serve.py is active."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os

out = Path("output/playwright")
out.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH"))
    page = browser.new_page()
    page.set_default_timeout(5500)
    page.on("pageerror",lambda e:print("script error",e))
    page.on("response",lambda r:print(r.status,r.url) if r.status>=400 else None)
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
        assert not dialog.is_visible()
        print(file,flush=True)
    page.set_viewport_size(dict(width=360,height=740))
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
    assert page.evaluate("testData.pageTitle===document.title && testData.pageUrl.includes('eskisehir.edu.tr') && testData.Aciklama==='Demo'")
    print("PASS")
    browser.close()
