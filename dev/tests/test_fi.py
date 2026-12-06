from playwright.sync_api import sync_playwright
import json
exec(open('test_n.py').read().split('\nerrs=[]\n')[0])
catalog[0]["catalog"]="fair"
# Made-up fair in the tracker's CSV format (no real business data in the repo)
SAMPLE = """Business,"Pa Chuck Creations, LLC"
Craft Fair Name,Sample Fair
Date of Craft Fair,2026-10-24
Sales Tax Rate (prices include tax),7%
Venmo Fee,$0.09 + 2.29%
Closed Out,"10/24/2026, 3:05:02 PM"

Sale #,Time,Method,Item,Price (tax included),Venmo Fee
1,"10/24/2026, 3:01:10 PM",Venmo,Quick price,10.00,0.32
2,"10/24/2026, 3:02:20 PM",Cash,Quick price,5.00,0.00
3,"10/24/2026, 3:03:30 PM",Venmo,Quick price,20.00,0.55
4,"10/24/2026, 3:04:40 PM",Cash,Quick price,8.00,0.00
5,"10/24/2026, 3:05:02 PM",Venmo,Quick price,15.00,0.43

Total Items Sold,5
Cash Collected,13.00
Venmo Collected,45.00
Taxable Sales,54.21
Sales Tax Due,3.79
Total Collected (tax included),58.00
Total Venmo Fees,1.30
Net Deposit After Fees,56.70
"""
open("/tmp/sample-fair.csv","w").write(SAMPLE)
errs=[]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=__import__("os").environ.get("CHROME") or None, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":1366,"height":1000})
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
    pg.goto(html)
    pg.evaluate("""(d)=>{ localStorage.clear(); localStorage.setItem('pcc_catalog_v1', JSON.stringify(d.catalog)); localStorage.setItem('pcc_materials_v1', JSON.stringify(d.mats)); }""", {"catalog":catalog,"mats":mats})
    pg.reload(); pg.wait_for_timeout(300)
    pg.evaluate("window.claude={use:async()=>({save:async(o)=>{ (window.__saves=window.__saves||[]).push({name:o.filename, data: typeof o.data==='string'?o.data:Array.from(o.data)}); return {status:'saved'}; }})}")
    pg.click("button[data-tab='fairs']"); pg.wait_for_timeout(200)
    pg.set_input_files("#fairImportInput", "/tmp/sample-fair.csv"); pg.wait_for_timeout(300)
    print("confirm:", pg.inner_text("#confirmTitle"), "|", pg.inner_text("#confirmText"), "|", pg.inner_text("#confirmOk"))
    pg.click("#confirmOk"); pg.wait_for_timeout(200)
    print("history:", pg.eval_on_selector_all("#fairHistory tbody tr:not(.fair-hist-detail)","rs=>rs.map(r=>r.innerText.replace(/\\s+/g,' '))"))
    pg.click("[data-fhview]"); pg.wait_for_timeout(100)
    print("details:", pg.inner_text(".fair-hist-detail").replace("\n"," | ")[:420])
    pg.screenshot(path="fi_hist.png", full_page=True)
    # re-export CSV from history and compare totals
    pg.click("[data-fhcsv]"); pg.wait_for_timeout(300)
    csv = pg.evaluate("window.__saves")[-1]["data"]
    print("re-export tail:\n" + "\n".join(csv.splitlines()[-8:]))
    # duplicate warning
    pg.set_input_files("#fairImportInput", "/tmp/sample-fair.csv"); pg.wait_for_timeout(300)
    print("dup:", pg.inner_text("#confirmOk"), "|", pg.inner_text("#confirmText")[:80]); pg.click("#confirmCancel")
    # app-format CSV with Item column round trip
    open("/tmp/app.csv","w").write(csv.replace("Sample Fair","Sample Fair Copy"))
    pg.set_input_files("#fairImportInput", "/tmp/app.csv"); pg.wait_for_timeout(300); pg.click("#confirmOk"); pg.wait_for_timeout(200)
    print("rows now:", pg.locator("#fairHistory tbody tr:not(.fair-hist-detail)").count())
    # bad file
    open("/tmp/bad.csv","w").write("a,b\n1,2\n")
    pg.set_input_files("#fairImportInput", "/tmp/bad.csv"); pg.wait_for_timeout(300)
    print("bad toast:", pg.inner_text("#toast"))
    st=json.loads(pg.evaluate("localStorage.getItem('pcc_fairs_v1')"))
    h=st["history"][0]
    sampl=[x for x in st["history"] if x["name"]=="Sample Fair"][0]
    assert len(sampl["sales"])==5 and sampl["date"]=="2026-10-24", sampl
    assert abs(sum(x["price"] for x in sampl["sales"])-58.0)<0.005
    assert "Total Venmo Fees,1.30" in csv and "Net Deposit After Fees,56.70" in csv and "Sales Tax Due,3.79" in csv, csv[-300:]
    print("stored:", h["name"], h["date"], len(h["sales"]), h["rates"], h["closedAt"], h["sales"][0])
    b.close()
print("ERRORS:", errs)
