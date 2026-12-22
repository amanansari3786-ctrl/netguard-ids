# -*- coding: utf-8 -*-
"""Recapture Threat Intel from a FRESH empty isolated DB (no stored findings/domains)."""
import os, sys, time, urllib.request
from pathlib import Path
from threading import Thread
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
CLEAN = ROOT / "testdata/figures_clean_test.db"
if CLEAN.exists():
    CLEAN.unlink()
os.environ["FORENSICS_TEST_DB"] = str(CLEAN)
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "docs_capture_isolated_only"
sys.path.insert(0, str(ROOT))
from app import create_app
from playwright.sync_api import sync_playwright
OUT = ROOT / "docs/figures/screens"
PORT = 5124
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
    pg.goto(f"http://127.0.0.1:{PORT}/threats", timeout=20000)
    pg.wait_for_load_state("networkidle", timeout=20000)
    body = pg.inner_text("body")
    print("body_len", len(body), "has_google", "google.com" in body, "has_notconfigured", "not configured" in body.lower())
    pg.screenshot(path=str(OUT / "fig_threats.png"))
    print("saved", (OUT / "fig_threats.png").stat().st_size)
    b.close()
