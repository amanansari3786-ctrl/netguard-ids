# -*- coding: utf-8 -*-
"""Recapture Timeline and Dashboard from the FRESH empty isolated DB (no seeded records)."""
import os, sys, time, urllib.request
from pathlib import Path
from threading import Thread
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
CLEAN = ROOT / "testdata/figures_clean_test.db"   # same DB used for clean threats shot
os.environ["FORENSICS_TEST_DB"] = str(CLEAN)
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "docs_capture_isolated_only"
sys.path.insert(0, str(ROOT))
from app import create_app
from playwright.sync_api import sync_playwright
OUT = ROOT / "docs/figures/screens"
PORT = 5125
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False), daemon=True).start()
for _ in range(60):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/login", timeout=2); break
    except Exception: time.sleep(0.5)
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    pg.goto(f"http://127.0.0.1:{PORT}/login")
    pg.fill("input[name=username]", "admin")
    pg.fill("input[name=password]", "TestPass123")
    pg.click("button[type=submit]")
    pg.wait_for_load_state("networkidle")
    for name, path, marker in [("fig_timeline.png", "/timeline", "Timeline")]:  # dashboard kept from seeded shot (no URLs, verified clean)
        pg.goto(f"http://127.0.0.1:{PORT}{path}", timeout=20000)
        pg.wait_for_load_state("networkidle", timeout=20000)
        body = pg.inner_text("body")
        # sensitive-pattern scan in visible text
        leaks = [s for s in ["google.com", "github.com", "accounts.google", "gstatic", "haveibeenpwned", "http://", "https://"] if s in body]
        print(name, "body_len", len(body), "leaks", leaks)
        pg.screenshot(path=str(OUT / name))
        print("saved", (OUT / name).stat().st_size)
    b.close()
