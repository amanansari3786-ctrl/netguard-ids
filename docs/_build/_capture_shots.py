# -*- coding: utf-8 -*-
"""Capture fresh UI screenshots from ISOLATED test DB only. Docs/figures/screens/*."""
import os, sys, time, urllib.request, json
from pathlib import Path
from threading import Thread
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
os.environ["FORENSICS_TEST_DB"] = str(ROOT / "testdata/test_evidence.db")
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "docs_capture_isolated_only"
sys.path.insert(0, str(ROOT))
from app import create_app
from playwright.sync_api import sync_playwright

OUT = ROOT / "docs/figures/screens"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 5123
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False), daemon=True).start()
for _ in range(60):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/login", timeout=2)
        break
    except Exception:
        time.sleep(0.5)

shots = [
    ("fig_dashboard.png", "/", "Upload Evidence"),
    ("fig_browsers.png", "/select-browser", "Browser"),
    ("fig_cases.png", "/cases", "Cases"),
    ("fig_threats.png", "/threats", "Threat"),
    ("fig_assistant.png", "/assistant", "Assistant"),
    ("fig_reports.png", "/reports/forensic", "Report"),
    ("fig_audit.png", "/audit", "Audit"),
    ("fig_ipintel.png", "/ip-intel", "IP"),
    ("fig_team.png", "/team", "Team"),
    ("fig_timeline.png", "/timeline", "Timeline"),
]
log = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
    pg.goto(f"http://127.0.0.1:{PORT}/login")
    pg.fill("input[name=username]", "admin")
    pg.fill("input[name=password]", "TestPass123")
    pg.click("button[type=submit]")
    pg.wait_for_load_state("networkidle")
    for name, path, marker in shots:
        try:
            pg.goto(f"http://127.0.0.1:{PORT}{path}", timeout=20000)
            pg.wait_for_load_state("networkidle", timeout=20000)
            body = pg.inner_text("body")
            ok = marker.lower() in body.lower()
            if not ok or "login" in pg.url.lower():
                log.append({"file": name, "status": "SKIP", "marker": marker, "url": pg.url})
                print("SKIP", name, "marker", ok, "url", pg.url)
                continue
            pg.screenshot(path=str(OUT / name), full_page=False)
            log.append({"file": name, "status": "OK", "bytes": (OUT / name).stat().st_size, "body_len": len(body)})
            print("OK", name, (OUT / name).stat().st_size, len(body))
        except Exception as e:
            log.append({"file": name, "status": "ERR", "error": repr(e)[:200]})
            print("ERR", name, repr(e)[:200])
    b.close()
(OUT / "capture_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
print("DONE", len([x for x in log if x["status"] == "OK"]), "of", len(shots))
