"""Phase 2 REAL browser tests — cases + chain of custody (isolated DB)."""
import os
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5000"
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (" :: " + detail if detail else ""))


with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(BASE + "/login")
    pg.fill('input[name=username]', os.environ.get("FORENSICS_USERNAME", "admin"))
    pg.fill('input[name=password]', os.environ.get("FORENSICS_PASSWORD", "TestPass123"))
    pg.click('button[type=submit]')

    # create case
    pg.goto(BASE + "/cases")
    check("cases page", "Investigation Cases" in pg.inner_text("body"))
    pg.fill('input[name=title]', "Phase2 verification case")
    pg.fill('input[name=investigator]', os.environ.get("FORENSICS_USERNAME", "admin"))
    pg.click('button:has-text("Create case")')
    body = pg.inner_text("body")
    check("case created", "Case " in body and "Phase2 verification case" in body, pg.url)
    cid = pg.url.rsplit("/", 1)[-1]

    # status + note
    pg.select_option('select[name=status]', "in_progress")
    pg.click('button:has-text("Update status")')
    check("status updated", "in_progress" in pg.inner_text("body"))
    pg.fill('input[name=note]', "Verified chain of custody")
    pg.click('button:has-text("Add note")')
    check("note added", "Verified chain of custody" in pg.inner_text("body"))

    # link evidence
    pg.select_option('select[name=evidence_id]', index=0)
    pg.click('button:has-text("Link evidence")')
    check("evidence linked", "linked to case" in pg.inner_text("body") or "Custody events" in pg.inner_text("body"))
    check("custody event visible", "linked_to_case" in pg.inner_text("body"))

    # evidence detail shows custody chain (open first linked evidence ID from case table)
    links = pg.query_selector_all('a[href^="/evidence/"]')
    if links:
        links[0].click()
        check("custody on evidence detail", "Chain of Custody" in pg.inner_text("body"))
    check("no JS errors", not errors, str(errors[:2]))
    b.close()

failed = sum(1 for _, ok in results if not ok)
print(f"\nTOTAL {len(results)} | PASSED {len(results)-failed} | FAILED {failed}")
