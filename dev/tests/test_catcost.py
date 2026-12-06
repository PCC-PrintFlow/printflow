"""Product Catalog / Craft Fair Catalog: 'Save PDF with Costs & Margins' builds an internal PDF doc."""
from playwright.sync_api import sync_playwright
import json, os, base64, subprocess
exec(open('test_n.py').read().split('\nerrs=[]\n')[0])
# make the sticker a purge-block maker so the "if block doesn't sell" column is exercised, and add a fair item
catalog.append({"id":"p5","name":"Dragon","part":"SB-DR1","custPart":"","price":10,"catalog":"fair","bom":[{"materialId":"m1","qty":20}],"printHours":1,"laborMin":0,"extraCost":0})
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
    assert pg.is_visible("#pdfCatalogCostBtn"), "cost PDF button should show in the Product Catalog"
    CAP = "window.__pdf=null; window.claude={use:async()=>({save:async(o)=>{ window.__pdf={name:o.filename, b64:btoa(String.fromCharCode.apply(null, Array.from(o.data)))}; return {status:'saved'}; }})}"
    def grab(tag):
        pg.evaluate(CAP)
        pg.click("#pdfCatalogCostBtn"); pg.wait_for_timeout(1800)
        r = pg.evaluate("window.__pdf")
        assert r, "no PDF was saved"
        raw = base64.b64decode(r["b64"]); assert raw[:5] == b"%PDF-" and len(raw) > 1500
        path = "catcost_%s.pdf" % tag; open(path, "wb").write(raw)
        txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
        return r["name"], txt
    name, txt = grab("main")
    print(name); print(txt)
    assert name.startswith("product-catalog-costs-margins-"), name
    assert "INTERNAL" in txt and all(w in txt.upper() for w in ("MARGIN","COST","PROFIT","PRICE"))
    assert "Keychain" in txt and "Sticker" in txt and "Dragon" not in txt
    assert "NaN" not in txt and "undefined" not in txt
    # numbers in the PDF match the on-screen catalog row (cost, margin)
    row = pg.locator("#catalogListWrap tr", has_text="Keychain").filter(has_text="PCC-KC-01").first.inner_text()
    import re
    cost_ui = re.search(r"\$(\d+\.\d\d)", row).group(0)
    marg_ui = re.search(r"(\d{1,3}\.\d)%$|(\d{1,3}\.\d)%Edit", row).group(0).replace("Edit","")[-5:].lstrip("0")
    print("ui row:", row.replace("\n"," | "), "->", cost_ui, marg_ui)
    kc_line = next(l for l in txt.splitlines() if "PCC-KC-01" in l)
    assert cost_ui in kc_line and marg_ui in kc_line, (kc_line, cost_ui, marg_ui)
    assert "no costs" in txt            # the sticker has none entered
    # Craft Fair view builds the fair version
    pg.click("[data-catview='fair']"); pg.wait_for_timeout(150)
    name2, txt2 = grab("fair")
    assert name2.startswith("craft-fair-catalog-costs-margins-"), name2
    assert "Dragon" in txt2 and "Sticker" not in txt2 and "INTERNAL" in txt2
    b.close()
print("ERRORS:", errs)
