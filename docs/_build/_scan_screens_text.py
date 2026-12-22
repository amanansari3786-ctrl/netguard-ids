# -*- coding: utf-8 -*-
"""Scan all screens for real URL/domain/secret patterns via rendered text (Playwright), clean DB."""
import os, sys, time, urllib.request, json, re
from pathlib import Path
from threading import Thread
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
os.environ["FORENSICS_TEST_DB"] = str(ROOT / "testdata/figures_clean_test.db")
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "docs_capture_isolated_only"
sys.path.insert(0, str(ROOT))
from app import create_app
from playwright.sync_api import sync_playwright
PORT = 5126
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False), daemon=True).start()
for _ in range(60):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/login", timeout=2); break
    except Exception: time.sleep(0.5)
paths = ["/", "/select-browser", "/cases", "/threats", "/assistant", "/reports/forensic", "/audit", "/ip-intel", "/team", "/evidence", "/investigate"]
pat = re.compile(r"https?://|www\.|\.com|\.org|accounts\.google|gstatic|haveibeenpwned|api[_-]?key\s*[=:]\s*\S+", re.I)
res = {}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    pg.goto(f"http://127.0.0.1:{PORT}/login")
    pg.fill("input[name=username]", "admin")
    pg.fill("input[name=password]", "TestPass123")
    pg.click("button[type=submit]")
    pg.wait_for_load_state("networkidle")
    for path in paths:
        pg.goto(f"http://127.0.0.1:{PORT}{path}", timeout=20000)
        pg.wait_for_load_state("networkidle", timeout=20000)
        body = pg.inner_text("body")
        hits = sorted(set(pat.findall(body)))
        res[path] = {"len": len(body), "leak_tokens": hits[:20]}
        print(path, "len", len(body), "leaks", hits[:10])
    b.close()
