"""Product Catalog: 'Save Order Form PDF' builds a fillable PDF with qty/color boxes and no prices."""
from playwright.sync_api import sync_playwright
import os, base64, subprocess
exec(open('test_n.py').read().split('\nerrs=[]\n')[0])
catalog.append({"id":"of_fair","name":"Fair Only Dragon","part":"SB-DR1","custPart":"","price":10,"catalog":"fair"})
for i in range(30):  # enough rows for a second page
    catalog.append({"id":"of%d"%i,"name":"Sample Widget %02d"%i,"part":"W-%02d"%i,"custPart":("CUST-%02d"%i if i<3 else ""),"price":7.77,"notes":"SECRET NOTE","catalog":"business"})
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":1280,"height":1000})
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
    pg.goto(html)
    pg.evaluate("""(d)=>{ localStorage.clear(); localStorage.setItem('pcc_catalog_v1', JSON.stringify(d.catalog)); localStorage.setItem('pcc_materials_v1', JSON.stringify(d.mats)); }""",
                {"catalog":catalog,"mats":mats})
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("button[data-tab='catalog']"); pg.wait_for_timeout(150)
    pg.evaluate("window.__pdf=null; window.claude={use:async()=>({save:async(o)=>{ window.__pdf={name:o.filename, b64:btoa(Array.from(o.data,c=>String.fromCharCode(c)).join(''))}; return {status:'saved'}; }})}")
    pg.click("#orderFormPdfBtn"); pg.wait_for_timeout(2500)
    r = pg.evaluate("window.__pdf")
    assert r and r["name"].startswith("order-form-"), r
    raw = base64.b64decode(r["b64"]); assert raw[:5] == b"%PDF-"
    open("orderform.pdf", "wb").write(raw)
    txt = subprocess.run(["pdftotext", "-layout", "orderform.pdf", "-"], capture_output=True, text=True).stdout
    assert "ORDER FORM" in txt and "Keychain" in txt and "Sample Widget 29" in txt and "Page 2 of" in txt
    assert "Cust PN: CUST-00" in txt and txt.count("Cust PN:") == sum(1 for c in catalog if c.get("custPart") and c.get("catalog") != "fair")
    for bad in ("$", "7.77", "SECRET", "Fair Only Dragon", "NaN", "undefined"):
        assert bad not in txt, bad
    names = pg.evaluate("""async (b64)=>{ const d=await PDFLib.PDFDocument.load(b64); return d.getForm().getFields().map(f=>f.getName()); }""", r["b64"])
    n = len([c for c in catalog if c.get("catalog") != "fair"])
    assert len([x for x in names if x.startswith("qty_")]) == n and len([x for x in names if x.startswith("color_")]) == n, names
    assert {"business","contact","phone","email","need_by","notes"} <= set(names)
    pg.click("[data-catview='fair']"); pg.wait_for_timeout(150)
    assert not pg.is_visible("#orderFormPdfBtn")
    b.close()
print("ERRORS:", errs)
