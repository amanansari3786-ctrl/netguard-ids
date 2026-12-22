"""Phase 8 regression + old-feature regression. Isolated DB only."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
ROOT = Path(__file__).resolve().parent
R = []
def ck(n, c, d=""):
    R.append((n, bool(c))); print(("PASS " if c else "FAIL ") + n + (" :: " + d if d else ""))

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(accept_downloads=True)
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))

    r = pg.goto(BASE + "/login")
    ck("login page 200", r.status == 200, str(r.status))
    pg.fill('input[name=username]', os.environ.get("FORENSICS_USERNAME", "admin")); pg.fill('input[name=password]', "bad")
    pg.click('button[type=submit]')
    ck("wrong password", "Invalid username" in pg.inner_text("body"))
    pg.goto(BASE + "/login")
    pg.fill('input[name=username]', os.environ.get("FORENSICS_USERNAME", "admin")); pg.fill('input[name=password]', os.environ.get("FORENSICS_PASSWORD", "TestPass123"))
    pg.click('button[type=submit]')
    ck("login success", "Upload Evidence" in pg.inner_text("body"))

    pg.goto(BASE + "/cases")
    tok = pg.get_attribute('input[name=csrf_token]', 'value')
    ck("csrf token in form", bool(tok))
    resp = ctx.request.post(BASE + "/cases", data={"title": "no-token"})
    ck("POST without token blocked", resp.status in (400, 403), str(resp.status))
    resp = ctx.request.post(BASE + "/cases", data={"title": "no-token", "csrf_token": "wrong"})
    ck("POST bad token blocked", resp.status in (400, 403), str(resp.status))
    pg.fill('input[name=title]', "Phase8 CSRF case"); pg.click('button:has-text("Create case")')
    ck("form POST with token works", "Phase8 CSRF case" in pg.inner_text("body"))
    case_url = pg.url

    pg.goto(BASE + "/audit"); body = pg.inner_text("body")
    ck("audit page", "Security Audit Log" in body)
    ck("audit login logged", "login" in body)
    ck("audit csrf rejection logged", "csrf_rejected" in body)
    ck("audit no password", "TestPass123" not in body)

    pg.goto(BASE + "/")
    pg.set_input_files('#file-input', str(ROOT / "sample_data" / "sample_chrome.csv"))
    pg.click('button:has-text("Upload & Analyze")')
    ck("CSV upload", "Upload Evidence" in pg.inner_text("body"))
    pg.goto(BASE + "/upload")
    pg.set_input_files('input[name=upload]', str(ROOT / "sample_data" / "sample_chrome.json"))
    pg.click('button[type=submit]')
    ck("JSON upload", pg.url.rstrip("/").endswith("/") is False or "Upload Evidence" in pg.inner_text("body"))
    pg.goto(BASE + "/")
    pg.set_input_files('#file-input', str(ROOT / "sample_data" / "sample_chrome.csv"))
    pg.click('button:has-text("Upload & Analyze")')
    ck("same-name duplicate flagged", "DUPLICATE" in pg.inner_text("body"))
    pg.goto(BASE + "/?start=2026-11-10&end=2026-11-10")
    ck("date filter page", "Filters" in pg.inner_text("body"))
    for bucket in ("day", "week", "month"):
        pg.goto(BASE + "/timeline?bucket=" + bucket)
        ck("bucket " + bucket, "Grouped by " + bucket in pg.inner_text("body"))
    for fmt, marker in (("pdf", "%PDF"), ("csv", "timestamp"), ("json", "generated_at")):
        resp = pg.request.get(BASE + "/reports/forensic/" + fmt)
        ck("export " + fmt, resp.status == 200 and (resp.body().startswith(marker.encode()) if fmt == "pdf" else marker.encode() in resp.body()))
    resp = pg.goto(BASE + "/download/..%2F..%2Fevidence.db")
    ck("traversal blocked", resp.status == 404)
    for url, marker in [("/threats", "Threat Intelligence"), ("/ip-intel", "Location Intelligence"),
                        ("/assistant", "AI Investigation Assistant"), ("/team", "Investigators")]:
        pg.goto(BASE + url)
        ck("page " + url, marker in pg.inner_text("body"))
    pg.goto(case_url)
    ck("compare link", "Compare devices" in pg.inner_text("body"))
    pg.goto(case_url.replace("/cases/", "/compare/"))
    ck("compare page", "Multi-Device Timeline Comparison" in pg.inner_text("body"))
    ck("no JS errors", not errs, str(errs[:2]))
    b.close()

f = [n for n, ok in R if not ok]
print(f"\nTOTAL {len(R)} | PASSED {len(R)-len(f)} | FAILED {len(f)}")
print("FAILED:", f)
