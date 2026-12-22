"""Phase 1 REAL browser UI tests via Playwright (not test_client)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
ROOT = Path(__file__).resolve().parent
import os
UPLOADS = Path(os.environ.get("FORENSICS_UPLOAD_DIR", ROOT / "uploads"))
SAMPLE = ROOT / "sample_data" / "sample_chrome.csv"
RESULTS = []


def check(name, cond, detail=""):
    RESULTS.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (" :: " + detail if detail else ""))


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))

        # 1. Login guard + wrong password + correct login
        page.goto(BASE + "/")
        check("guest redirected to login", "/login" in page.url, page.url)
        page.fill('input[name="username"]', os.environ.get("FORENSICS_USERNAME", "admin"))
        page.fill('input[name="password"]', "wrongpass")
        page.click('button[type="submit"]')
        check("wrong password rejected", "Invalid username" in page.inner_text("body"))
        # Fresh sign-in attempt after the failed one (realistic user flow)
        page.goto(BASE + "/login")
        page.fill('input[name="username"]', os.environ.get("FORENSICS_USERNAME", "admin"))
        page.fill('input[name="password"]', os.environ.get("FORENSICS_PASSWORD", "TestPass123"))
        page.click('button[type="submit"]')
        page.wait_for_load_state("networkidle")
        check("login success -> dashboard", "Upload Evidence" in page.inner_text("body"), page.url)
        print("DEBUG cookies after login:", page.context.cookies())

        # 2. Sidebar navigation links
        for href, marker in [
            ("/select-browser", "Browser"), ("/upload", "Upload"),
            ("/evidence", "Evidence"), ("/investigate", "Investigation"),
            ("/timeline", "Timeline"), ("/welcome", "Timeline Generator"),
        ]:
            page.goto(BASE + href)
            check("nav " + href, marker.lower() in page.inner_text("body").lower())

        # 3. Timeline buckets via real UI selects
        for bucket in ("day", "week", "month"):
            page.goto(BASE + "/timeline?bucket=" + bucket)
            check("timeline bucket " + bucket,
                  ("Grouped by " + bucket) in page.inner_text("body"))
        page.goto(BASE + "/timeline")
        page.select_option('select[name="bucket"]', "week")
        page.click('button[type="submit"]')
        check("bucket selector form works", "bucket=week" in page.url or "Grouped by week" in page.inner_text("body"))

        # 4. Same-name upload twice via real file input
        page.goto(BASE + "/")
        before = len(list(UPLOADS.glob("*")))
        page.set_input_files('#file-input', str(SAMPLE))
        page.click('button:has-text("Upload & Analyze")')
        page.wait_for_load_state("networkidle")
        check("upload #1 dashboard loads", "Upload Evidence" in page.inner_text("body"))
        page.goto(BASE + "/")
        page.set_input_files('#file-input', str(SAMPLE))
        page.click('button:has-text("Upload & Analyze")')
        page.wait_for_load_state("networkidle")
        body = page.inner_text("body")
        check("upload #2 duplicate flagged", "DUPLICATE" in body)
        after = len(list(UPLOADS.glob("*")))
        check("two distinct preserved files", after - before == 2, f"{before} -> {after}")

        # 5. Inclusive end date filter via UI
        page.goto(BASE + "/?start=2026-11-10&end=2026-11-10")
        check("inclusive filter page OK", "Filters" in page.inner_text("body"))

        # 6. Charts use local Chart.js (no CDN requests)
        cdn = []
        page.on("request", lambda r: cdn.append(r.url) if "cdn.jsdelivr.net" in r.url else None)
        page.goto(BASE + "/timeline")
        page.wait_for_load_state("networkidle")
        check("no CDN chart request", not cdn, str(cdn[:2]))
        check("local chart.js 200", page.request.get(BASE + "/static/vendor/chart.umd.min.js").status == 200)

        # 7. Path traversal through browser URL
        resp = page.goto(BASE + "/download/..%2F..%2Fevidence.db")
        check("traversal download blocked", resp.status == 404, str(resp.status))

        # 8. Logout
        page.goto(BASE + "/logout")
        check("logout redirects login", "/login" in page.url, page.url)
        page.goto(BASE + "/evidence")
        check("logged-out evidence redirect", "/login" in page.url)

        check("no JS console errors", not errors, str(errors[:3]))
        browser.close()

    failed = [n for n, ok, _ in RESULTS if not ok]
    print(f"\nTOTAL {len(RESULTS)} | PASSED {len(RESULTS)-len(failed)} | FAILED {len(failed)}")
    if failed:
        print("FAILED:", failed)


if __name__ == "__main__":
    main()
