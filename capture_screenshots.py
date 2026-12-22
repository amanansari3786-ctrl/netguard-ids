"""Capture real UI screenshots for the project report."""
from pathlib import Path
from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent / "report_screenshots"
OUT.mkdir(exist_ok=True)
BASE = "http://127.0.0.1:5005"

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    pg.goto(BASE + "/login")
    pg.fill('input[name=username]', 'admin')
    pg.fill('input[name=password]', 'TestPass123')
    pg.click('button[type=submit]')

    shots = [
        ("fig2_dashboard.png", "/", "Upload Evidence"),
        ("fig3_browsers.png", "/select-browser", "Browser & Profile Selection"),
        ("fig4_cases.png", "/cases", "Investigation Cases"),
        ("fig5_threats.png", "/threats", "Threat Intelligence"),
        ("fig6_assistant_before.png", "/assistant", "Investigation Assistant"),
        ("fig7_reports.png", "/reports/forensic", "Forensic Reports"),
        ("fig8_audit.png", "/audit", "Security Audit Log"),
    ]
    for name, path, marker in shots:
        pg.goto(BASE + path)
        assert marker in pg.inner_text("body"), (name, marker)
        pg.screenshot(path=str(OUT / name), full_page=True)
        print("saved", name)

    # AI assistant with a live offline answer
    pg.goto(BASE + "/assistant")
    pg.fill('textarea[name=question]', 'summarize activity')
    pg.click('button:has-text("Ask")')
    assert "CONFIRMED FACTS" in pg.inner_text("body")
    pg.screenshot(path=str(OUT / "fig6_assistant_answer.png"), full_page=True)
    print("saved fig6_assistant_answer.png")

    # Evidence detail with custody chain (open first evidence link)
    pg.goto(BASE + "/evidence")
    links = pg.query_selector_all('a[href^="/evidence/"]')
    if links:
        links[0].click()
        pg.screenshot(path=str(OUT / "fig4_evidence_detail.png"), full_page=True)
        print("saved fig4_evidence_detail.png")
    b.close()
