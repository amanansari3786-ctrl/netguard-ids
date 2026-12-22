# Regenerate presentation after removing Audit Log: new screenshot set, 10 slides.
import os, sys, json, shutil, sqlite3, time, urllib.request
from pathlib import Path
from threading import Thread
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK"); os.chdir(ROOT)
TEST = ROOT / "testdata"
DB = TEST / "presentation_evidence.db"; UP = TEST / "presentation_uploads"
LEG = TEST / "figures_dummy_legacy.db"
# fresh clean test DB
c = sqlite3.connect(DB)
c.execute("delete from evidence_records"); c.execute("delete from evidence")
c.execute("delete from analysis_sessions"); c.execute("delete from ip_findings"); c.commit(); c.close()
os.environ["FORENSICS_TEST_DB"] = str(DB)
os.environ["FORENSICS_UPLOAD_DIR"] = str(UP)
os.environ["FORENSICS_SECRET_KEY"] = "presentation_v2_2026"
sys.path.insert(0, str(ROOT))
import app.routes as rm
rm._legacy_store_path = lambda: str(LEG)
from app import create_app
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=5115, debug=False, use_reloader=False), daemon=True).start()
BASE = "http://127.0.0.1:5115"
for _ in range(50):
    try: urllib.request.urlopen(BASE+"/login", timeout=2); break
    except Exception: time.sleep(0.3)
from playwright.sync_api import sync_playwright
OUT = ROOT/"presentation_captures2"; OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(headless=True)
    pg=b.new_page(viewport={"width":1440,"height":900}, device_scale_factor=1)
    pg.set_default_timeout(25000)
    def go(path, marker):
        pg.goto(BASE+path, wait_until="networkidle")
        assert marker in pg.inner_text("body"), (path, marker)
    def snap(name):
        pg.screenshot(path=str(OUT/name), full_page=True); print("SHOT",name)
    go("/login","Sign in"); snap("00_login.png")
    pg.fill("input[name=username]",json.load(open("auth.json"))["username"])
    pg.fill("input[name=password]","TestPass123")
    pg.click("button[type=submit]"); pg.wait_for_load_state("networkidle")
    assert not pg.url.endswith("/login")
    nav=pg.inner_text("body")
    print("Audit nav gone:", "Audit Log" not in nav)
    go("/","Upload Evidence"); snap("01_dashboard_empty.png")
    pg.set_input_files("form[action='/'] input[name=upload]",str(TEST/"presentation_demo.csv"))
    pg.click("form[action='/'] button[type=submit]"); pg.wait_for_load_state("networkidle")
    snap("02_dashboard_uploaded.png")
    go("/investigate?q=example","Investigation"); snap("03_investigate.png")
    go("/timeline","Timeline"); snap("04_timeline.png")
    go("/select-browser","Browser"); snap("05_browsers.png")
    go("/evidence","Evidence"); snap("06_evidence.png")
    go("/cases","Case"); snap("07_cases.png")
    go("/reports/forensic","Forensic Reports"); snap("08_reports.png")
    go("/ip-intel","IP"); snap("09_ipintel.png")
    go("/team","Team"); snap("10_team.png")
    b.close()
for db,t in [("browser_history_store.db",["urls","visits"]),("evidence.db",["evidence","evidence_records","analysis_sessions"])]:
    cc=sqlite3.connect(db); print("PROD",db,{x:cc.execute(f"select count(*) from {x}").fetchone()[0] for x in t})
print("done")
