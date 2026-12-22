# -*- coding: utf-8 -*-
"""Capture fresh real-UI screenshots from isolated test DB for current-project PPT/DOC."""
import os, sys
from pathlib import Path
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
os.environ["FORENSICS_TEST_DB"] = str(ROOT / "testdata/test_evidence.db")
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "presentation_capture_2026"
sys.path.insert(0, str(ROOT))
from app import create_app
from playwright.sync_api import sync_playwright

OUT = ROOT / "report_screenshots_new"
OUT.mkdir(exist_ok=True)
app = create_app()
from threading import Thread
srv = Thread(target=lambda: app.run(host="127.0.0.1", port=5099, debug=False, use_reloader=False), daemon=True)
srv.start()
import time, urllib.request
for _ in range(40):
    try:
        urllib.request.urlopen("http://127.0.0.1:5099/login", timeout=2); break
    except Exception: time.sleep(0.5)

shots = [
    ("fig2_dashboard.png", "/", "Dashboard", 1400),
    ("fig3_browsers.png", "/select-browser", "Browser", 1100),
    ("fig4_cases.png", "/cases", "Cases", 1100),
    ("fig5_threats.png", "/threats", "Threat", 1100),
    ("fig6_assistant.png", "/assistant", "Assistant", 1100),
    ("fig7_reports.png", "/reports/forensic", "Report", 1100),
    ("fig8_audit.png", "/audit", "Audit", 1100),
    ("fig9_intel.png", "/ip-intel", "IP", 1100),
    ("fig10_team.png", "/team", "Team", 1100),
    ("fig11_timeline.png", "/timeline", "Timeline", 1100),
]
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width":1440,"height":900}, device_scale_factor=1)
    pg.goto("http://127.0.0.1:5099/login")
    pg.fill("input[name=username]", "admin")
    pg.fill("input[name=password]", "TestPass123")
    pg.click("button[type=submit]")
    pg.wait_for_load_state("networkidle")
    print("login url:", pg.url)
    for name, path, marker, h in shots:
        try:
            pg.goto("http://127.0.0.1:5099" + path, timeout=20000)
            pg.wait_for_load_state("networkidle", timeout=20000)
            body = pg.inner_text("body")
            print(name, "->", pg.url, "marker", marker in body, "len", len(body))
            if "login" in pg.url.lower():
                print("  LOGIN REDIRECT - skip"); continue
            pg.set_viewport_size({"width":1440,"height":min(h,900)})
            pg.screenshot(path=str(OUT/name), full_page=True)
            print("  saved", name, (OUT/name).stat().st_size)
        except Exception as e:
            print("  ERR", name, repr(e)[:200])
    b.close()
