"""Phase 9 FINAL regression — all features, isolated DB only."""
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

    # P1: login + nav
    pg.goto(BASE + "/"); ck("guest guard", "/login" in pg.url)
    pg.fill('input[name=username]', os.environ.get("FORENSICS_USERNAME", "admin")); pg.fill('input[name=password]', os.environ.get("FORENSICS_PASSWORD", "TestPass123"))
    pg.click('button[type=submit]'); ck("login", "Upload Evidence" in pg.inner_text("body"))
    for href, marker in [("/", "Dashboard"), ("/select-browser", "Browser"),
                         ("/upload", "Upload"), ("/evidence", "Evidence"),
                         ("/cases", "Cases"), ("/threats", "Threat Intelligence"),
                         ("/ip-intel", "Location Intelligence"), ("/assistant", "Assistant"),
                         ("/team", "Investigators"), ("/reports/forensic", "Forensic Reports"),
                         ("/audit", "Audit Log"), ("/investigate", "Investigation"),
                         ("/timeline", "Timeline"), ("/welcome", "Timeline Generator")]:
        pg.goto(BASE + href)
        ck("nav " + href, marker.lower() in pg.inner_text("body").lower())

    # P1: upload / filters / charts
    pg.goto(BASE + "/")
    pg.set_input_files('#file-input', str(ROOT / "sample_data" / "sample_chrome.csv"))
    pg.click('button:has-text("Upload & Analyze")')
    ck("CSV upload", "Upload Evidence" in pg.inner_text("body"))
    pg.goto(BASE + "/upload")
    pg.set_input_files('input[name=upload]', str(ROOT / "sample_data" / "sample_chrome.json"))
    pg.click('button[type=submit]')
    ck("JSON upload", "Upload Evidence" in pg.inner_text("body"))
    pg.goto(BASE + "/")
    pg.set_input_files('#file-input', str(ROOT / "sample_data" / "sample_chrome.csv"))
    pg.click('button:has-text("Upload & Analyze")')
    ck("duplicate flag", "DUPLICATE" in pg.inner_text("body"))
    pg.goto(BASE + "/?start=2026-11-10&end=2026-11-10")
    ck("inclusive filter", "Filters" in pg.inner_text("body"))
    for bucket in ("day", "week", "month"):
        pg.goto(BASE + "/timeline?bucket=" + bucket)
        ck("chart " + bucket, "Grouped by " + bucket in pg.inner_text("body"))
    ck("local chartjs", pg.request.get(BASE + "/static/vendor/chart.umd.min.js").status == 200)
    resp = pg.goto(BASE + "/download/..%2F..%2Fevidence.db")
    ck("traversal 404", resp.status == 404)

    # P2/P6: case + custody + compare
    pg.goto(BASE + "/cases")
    pg.fill('input[name=title]', "Final regression case"); pg.click('button:has-text("Create case")')
    ck("case create", "Final regression case" in pg.inner_text("body"))
    pg.select_option('select[name=status]', "in_progress"); pg.click('button:has-text("Update status")')
    ck("case status", "in_progress" in pg.inner_text("body"))
    pg.select_option('select[name=evidence_id]', index=0); pg.click('button:has-text("Link evidence")')
    ck("custody event", "linked_to_case" in pg.inner_text("body"))
    pg.goto(pg.url.replace("/cases/", "/compare/"))
    ck("device compare", "Multi-Device Timeline Comparison" in pg.inner_text("body"))

    # P3/P4/P5: intel + assistant
    pg.goto(BASE + "/threats"); pg.click('button:has-text("Scan active evidence")')
    ck("offline threat scan", "Scanned" in pg.inner_text("body"))
    pg.goto(BASE + "/ip-intel"); pg.click('button:has-text("Extract IPs")')
    ck("ip extraction", "Extracted" in pg.inner_text("body"))
    pg.goto(BASE + "/assistant"); pg.fill('textarea[name=question]', "summarize")
    pg.click('button:has-text("Ask")')
    ck("AI default OFF", "No evidence data is sent" in pg.inner_text("body"))

    # P7: reports
    for fmt, marker in (("pdf", "%PDF"), ("csv", "timestamp"), ("json", "generated_at")):
        r = pg.request.get(BASE + "/reports/forensic/" + fmt)
        ck("report " + fmt, r.status == 200 and (r.body().startswith(marker.encode()) if fmt == "pdf" else marker.encode() in r.body()))

    # P8: CSRF + audit
    pg.goto(BASE + "/cases")
    r = ctx.request.post(BASE + "/cases", data={"title": "forged"})
    ck("CSRF forged blocked", r.status == 403)
    pg.goto(BASE + "/audit")
    ck("audit log", "csrf_rejected" in pg.inner_text("body") and "TestPass123" not in pg.inner_text("body"))

    # P1: logout
    pg.goto(BASE + "/logout")
    ck("logout", "/login" in pg.url)
    pg.goto(BASE + "/evidence")
    ck("post-logout guard", "/login" in pg.url)
    ck("no JS errors", not errs, str(errs[:2]))
    b.close()

f = [n for n, ok in R if not ok]
print(f"\nTOTAL {len(R)} | PASSED {len(R)-len(f)} | FAILED {len(f)}")
print("FAILED:", f)
