# -*- coding: utf-8 -*-
"""Capture REAL app screens for the step-by-step presentation video.
Isolated test DB + dummy legacy DB. Production evidence untouched."""
import os, sys, json, shutil, sqlite3, time, urllib.request
from pathlib import Path
from threading import Thread

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
TEST = ROOT / "testdata"
DB  = TEST / "presentation_evidence.db"
UP  = TEST / "presentation_uploads"
LEG = TEST / "figures_dummy_legacy.db"
if DB.exists(): DB.unlink()
shutil.copy2(TEST / "figures_clean_test.db", DB)
UP.mkdir(exist_ok=True)
os.environ["FORENSICS_TEST_DB"] = str(DB)
os.environ["FORENSICS_UPLOAD_DIR"] = str(UP)
os.environ["FORENSICS_SECRET_KEY"] = "presentation_video_2026"
sys.path.insert(0, str(ROOT))
import app.routes as routes_mod
routes_mod._legacy_store_path = lambda: str(LEG)
from app import create_app
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=5113, debug=False, use_reloader=False), daemon=True).start()
BASE = "http://127.0.0.1:5113"
for _ in range(50):
    try:
        urllib.request.urlopen(BASE + "/login", timeout=2); break
    except Exception:
        time.sleep(0.3)

from playwright.sync_api import sync_playwright
OUT = ROOT / "presentation_captures"; OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width":1440,"height":900}, device_scale_factor=1)
    pg.set_default_timeout(25000)
    def go(path, marker=None):
        pg.goto(BASE + path, wait_until="networkidle")
        if marker:
            body = pg.inner_text("body")
            assert marker in body, (path, marker, body[:200])
        print("PAGE", path, "->", pg.url, "OK")
    def snap(name, h=900):
        pg.set_viewport_size({"width":1440,"height":h})
        pg.screenshot(path=str(OUT/name), full_page=True)
        print("SHOT", name, (OUT/name).stat().st_size)
    def api(path):
        r=urllib.request.urlopen(BASE+path, timeout=10)
        return r.status, r.read()[:200]

    go("/login", "Sign in")
    snap("00_login.png")

    pg.fill("input[name=username]", json.load(open("auth.json"))["username"])
    pg.fill("input[name=password]", "TestPass123")
    pg.click("button[type=submit]")
    pg.wait_for_load_state("networkidle")
    assert pg.url.rstrip("/").endswith("5113"), pg.url
    print("LOGIN OK")

    go("/", "Upload Evidence")
    snap("01_dashboard_empty.png")

    # REAL upload through the UI
    pg.set_input_files("form[action='/'] input[name=upload]", str(TEST/"presentation_demo.csv"))
    pg.click("form[action='/'] button[type=submit]")
    pg.wait_for_load_state("networkidle")
    body = pg.inner_text("body")
    assert "Stored evidence" in body or "records" in body.lower(), body[:300]
    print("UPLOAD OK — flash:", [x for x in body.splitlines() if "SHA-256" in x][:1])
    snap("02_dashboard_uploaded.png")

    go("/investigate?q=example", "Investigation")
    snap("03_investigate.png")
    go("/timeline", "Timeline")
    snap("04_timeline.png")
    go("/select-browser", "Browser")
    snap("05_browsers.png")
    go("/evidence", "Evidence")
    snap("06_evidence.png")
    go("/cases", "Case")
    snap("07_cases.png")
    go("/reports/forensic", "Forensic Reports")
    snap("08_reports.png")
    go("/audit", "Audit")
    snap("09_audit.png")
    go("/ip-intel", "IP")
    snap("10_ipintel.png")
    go("/team", "Team")
    snap("11_team.png")
    b.close()

print("CAPTURE DONE", len(list(OUT.glob('*.png'))), "shots")
for db,tables in [("browser_history_store.db",["urls","visits"]),("evidence.db",["evidence","evidence_records","analysis_sessions"])]:
    c=sqlite3.connect(db)
    print("PROD", db, {t:c.execute(f"select count(*) from {t}").fetchone()[0] for t in tables})
print("PROD uploads", len([x for x in Path("uploads").iterdir() if x.is_file()]))
