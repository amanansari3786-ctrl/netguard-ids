# -*- coding: utf-8 -*-
"""Capture dashboard viewport-only (landscape) for PPT."""
import os, sys, time, urllib.request
from pathlib import Path
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
os.environ["FORENSICS_TEST_DB"] = str(ROOT / "testdata/test_evidence.db")
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "presentation_capture_2026"
sys.path.insert(0, str(ROOT))
from app import create_app
from threading import Thread
from playwright.sync_api import sync_playwright
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=5101, debug=False, use_reloader=False), daemon=True).start()
for _ in range(40):
    try:
        urllib.request.urlopen("http://127.0.0.1:5101/login", timeout=2); break
    except Exception: time.sleep(0.5)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width":1440,"height":900}, device_scale_factor=1)
    pg.goto("http://127.0.0.1:5101/login")
    pg.fill("input[name=username]", "admin")
    pg.fill("input[name=password]", "TestPass123")
    pg.click("button[type=submit]")
    pg.wait_for_load_state("networkidle")
    pg.screenshot(path=str(ROOT/"report_screenshots_new/fig2_dashboard_wide.png"))
    print("saved wide dashboard", (ROOT/"report_screenshots_new/fig2_dashboard_wide.png").stat().st_size)
    b.close()
