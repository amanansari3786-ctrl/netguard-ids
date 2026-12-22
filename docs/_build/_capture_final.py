# -*- coding: utf-8 -*-
"""Capture 10 UI screenshots from the fully dummy isolated DB at 1920x1080.
Writes only docs/figures/screens_final/. Verifies leaked strings on each page.
"""
import os, sys, time, json, re, sqlite3, urllib.request
from pathlib import Path
from threading import Thread

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
os.environ["FORENSICS_TEST_DB"] = str(ROOT / "testdata/figures_clean_test.db")
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "docs_isolated_capture_only"
sys.path.insert(0, str(ROOT))
from app import create_app
from playwright.sync_api import sync_playwright

# The dashboard/timeline fallback reads browser_history_store.db directly
# (app/routes.py:_legacy_store_path) and ignores FORENSICS_TEST_DB. For the
# screenshots, point that runtime function at an all-dummy copy instead.
import app.routes as routes_mod
DUMMY_LEGACY = ROOT / "testdata/figures_dummy_legacy.db"
src_c = sqlite3.connect(str(ROOT / "browser_history_store.db"))
dst_c = sqlite3.connect(str(DUMMY_LEGACY))
dst_c.executescript("DROP TABLE IF EXISTS urls; DROP TABLE IF EXISTS visits;"
                    "CREATE TABLE urls (id INTEGER PRIMARY KEY, url TEXT, title TEXT, source_browser TEXT, source_profile TEXT);"
                    "CREATE TABLE visits (id INTEGER PRIMARY KEY, url_id INTEGER, visit_time TEXT, domain TEXT);")
for i, (u, title, ts, dom) in enumerate([
    ("https://example.com/", "Example Home", "2026-11-20 09:05:11", "example.com"),
    ("https://example.org/news", "Sample News", "2026-11-20 10:02:33", "example.org"),
    ("https://example.net/login", "Sample Portal", "2026-11-20 10:25:44", "example.net"),
], 1):
    dst_c.execute("INSERT INTO urls VALUES (?,?,?,?,?)", (i, u, title, "Example Browser", "Test Profile"))
    dst_c.execute("INSERT INTO visits VALUES (?,?,?,?)", (i, i, ts, dom))
dst_c.commit(); dst_c.close(); src_c.close()
routes_mod._legacy_store_path = lambda: str(DUMMY_LEGACY)

OUT = ROOT / "docs/figures/screens_final"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 5137
app = create_app()
Thread(target=lambda: app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False), daemon=True).start()
for _ in range(60):
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/login", timeout=2)
        break
    except Exception:
        time.sleep(0.5)

shots = [
    ("fig_dashboard.png", "/", "Records"),
    ("fig_browsers.png", "/select-browser", "Import"),
    ("fig_cases.png", "/cases", "Case"),
    ("fig_threats.png", "/threats", "Threat"),
    ("fig_assistant.png", "/assistant", "Assistant"),
    ("fig_reports.png", "/reports/forensic", "Report"),
    ("fig_audit.png", "/audit", "Audit"),
    ("fig_ipintel.png", "/ip-intel", "IP"),
    ("fig_team.png", "/team", "Team"),
    ("fig_timeline.png", "/timeline", "Timeline"),
]
LEAK = re.compile(r"google\.com|chatgpt\.com|chat\.openai\.com|openbugbounty|Browser-History-Forensics-WORK|151\.0\.0\.0|1\.0\.1\.1|youtube\.com|wikipedia\.org|github\.com|stackoverflow\.com|TestPass123|auth\.json|SECRET_KEY", re.I)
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
            hits = sorted(set(m.group(0) for m in LEAK.finditer(body)))
            ok_marker = marker.lower() in body.lower()
            login = "/login" in pg.url.lower()
            clipped = pg.evaluate("""() => {
                const bad=[];
                document.querySelectorAll('body *').forEach(e=>{
                  const r=e.getBoundingClientRect();
                  if(r.width>0&&r.height>0&&(r.right>window.innerWidth+2||r.bottom>window.innerHeight+2))
                    bad.push(e.tagName+'.'+(e.className||'').toString().slice(0,40));
                }); return bad.slice(0,8);
            }""")
            status = "OK" if ok_marker and not login and not hits and not clipped else "FAIL"
            pg.screenshot(path=str(OUT / name), full_page=False)
            rec = {"file": name, "path": path, "status": status, "marker": ok_marker,
                   "login": login, "leaks": hits, "clipped": clipped,
                   "bytes": (OUT / name).stat().st_size, "body_len": len(body)}
            log.append(rec)
            print(status, name, rec["bytes"], "leaks", hits, "clipped", clipped)
        except Exception as e:
            log.append({"file": name, "path": path, "status": "ERR", "error": repr(e)[:300]})
            print("ERR", name, repr(e)[:300])
    b.close()
(OUT / "capture_log.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
print("TOTAL", len(shots), "OK", len([x for x in log if x["status"] == "OK"]))
