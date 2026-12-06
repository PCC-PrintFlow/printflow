from playwright.sync_api import sync_playwright
import json, os
html = "file://" + os.environ.get("PRINTFLOW_HTML", os.path.abspath("../printflow.html"))
errs=[]
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None, args=["--no-sandbox"])
    pg = b.new_page(viewport={"width":1100,"height":1200})
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
    pg.goto(html)
    # an OLD saved fair (no fee/contact fields) must still load and show unchanged totals
    old = {"current":{"name":"Old","date":"2026-10-01","method":"venmo","sales":[]},
           "history":[{"id":"h0","name":"Legacy Fair","date":"2026-09-01","method":"venmo","closedAt":"2026-09-01T20:00:00.000Z",
                       "rates":{"tax":7,"vFixed":0.09,"vPct":2.29},
                       "sales":[{"id":"s1","price":10,"time":"2026-09-01T15:00:00.000Z","method":"cash","productId":"","name":""}]}]}
    pg.evaluate("(d)=>{ localStorage.clear(); localStorage.setItem('pcc_fairs_v1', JSON.stringify(d)); localStorage.setItem('pcc_settings_v1', JSON.stringify({fairTaxRate:7,venmoFixed:0.09,venmoPct:2.29})); }", old)
    pg.reload(); pg.wait_for_timeout(300)
    pg.click("button[data-tab='fairs']"); pg.wait_for_timeout(200)
    pg.click("[data-fhview='h0']")
    t = pg.inner_text("#fhd-h0").replace("\n"," | ")
    assert "Net deposit after fees" in t and "Registration fee" not in t and "Coordinator" not in t, t
    # current fair: fees + contact persist
    pg.fill("#fairName","Spring Fling"); pg.fill("#fairRegFee","35"); pg.fill("#fairDonation","10.50")
    pg.fill("#fairCoName","Pat Smith"); pg.fill("#fairCoEmail","pat@example.org"); pg.fill("#fairCoPhone","260-555-0100")
    pg.click("[data-fprice='10']"); pg.wait_for_timeout(100)
    tt = pg.inner_text("#fairTotals").replace("\n"," | ")
    assert "Registration fee" in tt and "$35.00" in tt and "Donation" in tt and "$10.50" in tt and "Net after fair costs" in tt, tt
    cur = json.loads(pg.evaluate("localStorage.getItem('pcc_fairs_v1')"))["current"]
    assert cur["regFee"]==35 and cur["donation"]==10.5 and cur["contact"]["email"]=="pat@example.org", cur
    # close out keeps them
    pg.evaluate("window.claude={use:async()=>({save:async(o)=>({status:'saved'})})}")
    pg.click("#fairCloseBtn"); pg.click("#confirmOk"); pg.wait_for_timeout(200)
    st = json.loads(pg.evaluate("localStorage.getItem('pcc_fairs_v1')"))
    rec = [h for h in st["history"] if h["name"]=="Spring Fling"][0]
    assert rec["regFee"]==35 and rec["contact"]["name"]=="Pat Smith"
    assert st["current"]["regFee"]==0 and st["current"]["contact"]["name"]==""
    # add a past fair by hand
    pg.click("#fairAddPastBtn"); assert pg.is_visible("#fairEditModal")
    pg.fill("#feName","Harvest Days"); pg.fill("#feDate","2026-08-15"); pg.fill("#feReg","50"); pg.fill("#feDon","20")
    pg.fill("#feCoName","Lee Jones"); pg.fill("#feCoEmail","lee@harvest.org"); pg.fill("#feCoPhone","(260) 555-0199")
    pg.fill("#feCash","120"); pg.fill("#feVenmo","214"); pg.fill("#feVenmoFee","6.50")
    pg.click("#feSave"); pg.wait_for_timeout(200)
    st = json.loads(pg.evaluate("localStorage.getItem('pcc_fairs_v1')"))
    hd = [h for h in st["history"] if h["name"]=="Harvest Days"][0]
    assert len(hd["sales"])==2 and hd["sales"][1]["fee"]==6.5 and hd["regFee"]==50
    pg.click("[data-fhview='%s']" % hd["id"])
    d = pg.inner_text("#fhd-%s" % hd["id"]).replace("\n"," | "); print(d)
    assert "Total collected (tax included) | $334.00" in d and "Venmo fees | $6.50" in d, d
    assert "Net after fair costs | $257.50" in d, d   # 334 - 6.5 - 50 - 20
    assert "Lee Jones" in d and "lee@harvest.org" in d
    # edit it
    pg.click("[data-fhedit='%s']" % hd["id"]); pg.fill("#feReg","55"); pg.fill("#feCoPhone","260-555-0123"); pg.click("#feSave"); pg.wait_for_timeout(150)
    st = json.loads(pg.evaluate("localStorage.getItem('pcc_fairs_v1')"))
    hd = [h for h in st["history"] if h["name"]=="Harvest Days"][0]
    assert hd["regFee"]==55 and hd["contact"]["phone"]=="260-555-0123" and len(hd["sales"])==2
    # CSV carries fees + contact and imports back
    pg.evaluate("window.__csv=null; window.claude={use:async()=>({save:async(o)=>{ window.__csv=o.data; return {status:'saved'}; }})}")
    pg.click("[data-fhcsv='%s']" % hd["id"]); pg.wait_for_timeout(200)
    csv = pg.evaluate("window.__csv"); print(csv[:400])
    assert "Registration Fee,55.00" in csv and "Coordinator Email,lee@harvest.org" in csv
    # importing that CSV back restores fees + coordinator
    open("/tmp/fairfees-roundtrip.csv","w").write(csv)
    pg.set_input_files("#fairImportInput", "/tmp/fairfees-roundtrip.csv"); pg.wait_for_timeout(300)
    pg.click("#confirmOk"); pg.wait_for_timeout(200)
    st = json.loads(pg.evaluate("localStorage.getItem('pcc_fairs_v1')"))
    imp = [h for h in st["history"] if h.get("importedAt")][0]
    assert imp["regFee"]==55 and imp["donation"]==20 and imp["contact"]["email"]=="lee@harvest.org", imp
    pg.screenshot(path="fairfees.png")
print("ERRORS:", errs)
