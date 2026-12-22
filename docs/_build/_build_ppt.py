# -*- coding: utf-8 -*-
"""Build docs/Project_Presentation.pptx: 15 plain college-style slides, real screenshots."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
DOCS = ROOT / "docs"
SCR = DOCS / "figures/screens_final"
FIG = DOCS / "figures"
NAVY = RGBColor(23, 42, 79)
BLUE = RGBColor(37, 99, 235)
LIGHT = RGBColor(238, 244, 252)
GREY = RGBColor(90, 100, 115)
WHITE = RGBColor(255, 255, 255)

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
blank = prs.slide_layouts[6]

def rect(s, l, t, w, h, color, line=None):
    sh = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = color
    sh.line.fill.background() if line is None else None
    return sh

def txt(s, text, l, t, w, h, size=20, color=NAVY, bold=False, align=PP_ALIGN.LEFT, font="Calibri"):
    box = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]; p.alignment = align
    r = p.add_run(); r.text = text
    r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = font
    return box

def bullets(s, items, l, t, w, h, size=17, gap=8):
    box = s.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = box.text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "•  " + item
        p.font.size = Pt(size); p.font.color.rgb = NAVY
        p.space_after = Pt(gap)
    return box

def base(title, num, subtitle=None):
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, 13.333, 7.5, WHITE)
    rect(s, 0, 0, 13.333, 0.16, NAVY)
    rect(s, 0.55, 0.42, 0.12, 0.52, BLUE)
    txt(s, title, 0.85, 0.36, 11.8, 0.7, 29, NAVY, True)
    if subtitle:
        txt(s, subtitle, 0.88, 1.03, 11.6, 0.4, 14, GREY)
    txt(s, "Browser History Forensics  |  Aman Dhobi", 0.55, 7.05, 8, 0.3, 10, GREY)
    txt(s, str(num), 12.2, 7.05, 0.6, 0.3, 10, GREY, align=PP_ALIGN.RIGHT)
    return s

def note(s, text):
    s.notes_slide.notes_text_frame.text = text

# 1 Title
s = prs.slides.add_slide(blank)
rect(s, 0, 0, 13.333, 7.5, NAVY)
rect(s, 0, 2.45, 13.333, 0.08, BLUE)
txt(s, "Browser History Forensics", 0.9, 2.6, 11.5, 0.9, 40, WHITE, True, PP_ALIGN.CENTER)
txt(s, "A Local Forensic-Style Investigation Support Tool", 0.9, 3.65, 11.5, 0.6, 22, LIGHT, align=PP_ALIGN.CENTER)
txt(s, "Academic Project Presentation  |  Aman Dhobi", 0.9, 4.7, 11.5, 0.5, 18, LIGHT, align=PP_ALIGN.CENTER)
txt(s, "Mangalayatan University, Surat  |  2026-27", 0.9, 5.25, 11.5, 0.4, 14, LIGHT, align=PP_ALIGN.CENTER)
note(s, "This deck follows the report structure. Only implemented and tested features are shown.")

# 2 Problem
s = base("Problem", 2, "Why raw browser history is hard to investigate safely")
bullets(s, ["Raw browser databases are difficult to read without altering them",
            "Earlier prototype overwrote preserved uploads on re-upload",
            "Same-day time filters silently missed records",
            "Two routes competed for the dashboard URL",
            "Charts depended on a CDN; offline use failed",
            "No login, roles or CSRF protection",
            "No cases, custody, threat, IP, assistant or comparison views"], 1.0, 1.6, 11.3, 5.0)
note(s, "These gaps were recorded in the Phase 0 audit before any changes were made.")

# 3 Objectives
s = base("Objectives", 3)
bullets(s, ["Preserve originals byte-for-byte with SHA-256",
            "Acquire browser history read-only",
            "Fix upload, filter and routing defects",
            "Search, filter, chart and detect duplicates",
            "Add cases, custody, threat and IP views",
            "Enable opt-in assistant and multi-device comparison",
            "Produce CSV/PDF reports with hashes",
            "Protect the tool with login, roles, CSRF and audit"], 1.0, 1.5, 11.3, 5.2)
note(s, "Each objective maps to a module that was implemented and verified in phase tests.")

# 4 Existing issues
s = base("Existing Issues (Phase 0)", 4, "Residual gaps before the upgrade")
rows = [["Area", "Before", "After"],
        ["Upload", "Overwrite + double save", "Unique timestamped name, single write"],
        ["Filters", "startswith() date bug", "Inclusive range comparison"],
        ["Routing", "Duplicate '/' handler", "Single dashboard route"],
        ["Security", "No auth / CSRF", "Login, roles, CSRF, audit"],
        ["Charts", "CDN dependency", "Local Chart.js bundle"]]
tb = s.shapes.add_table(len(rows), 3, Inches(0.9), Inches(1.6), Inches(11.5), Inches(4.4)).table
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        c = tb.cell(i, j); c.text = v
        for p in c.text_frame.paragraphs:
            p.font.size = Pt(14 if i else 15); p.font.bold = i == 0; p.font.color.rgb = NAVY
note(s, "The Phase 0 audit listed 13 critical and minor gaps; the highest-impact ones are shown.")

# 5 Architecture
s = base("Architecture", 5, "Layered local application")
s.shapes.add_picture(str(FIG / "architecture.png"), Inches(1.2), Inches(1.35), width=Inches(10.9))
note(s, "Data sources feed the Flask layer, which calls core modules and stores results in SQLite. All acquisition is read-only.")

# 6 Tech stack
s = base("Tech Stack", 6)
bullets(s, ["Python 3.x + Flask 3.x + Jinja2 templates",
            "SQLite 3: evidence DB, legacy store, sessions, findings, audit",
            "Read-only sqlite3 adapters for Firefox and Chromium history",
            "Locally bundled Chart.js for offline charts",
            "ReportLab / CSV / JSON for exports",
            "Playwright headless Chromium for real-browser tests",
            "python-docx / python-pptx / Pillow for documentation",
            "PyInstaller spec and install scripts for Windows"], 1.0, 1.5, 11.3, 5.3)
note(s, "No external chart CDN is required; the tool runs offline except for explicitly enabled optional APIs.")

# 7 Core features
s = base("Core Features", 7)
bullets(s, ["Read-only browser/profile import and CSV/JSON upload",
            "Search, date/domain/browser filters, sorting, pagination",
            "Hour/day/week/month timeline and top domains",
            "Read-only duplicate detection",
            "Cases, chain of custody and multi-device comparison",
            "Offline threat heuristics and evidence-derived IP observations",
            "Forensic PDF, CSV and JSON reports",
            "Login, viewer role, CSRF token and audit log"], 1.0, 1.5, 11.3, 5.3)
note(s, "Every listed feature exists in source and was exercised in phase-wise Playwright tests.")

# 8 Forensic integrity
s = base("Forensic Integrity (Flow)", 8)
s.shapes.add_picture(str(FIG / "integrity_flow.png"), Inches(0.9), Inches(1.5), width=Inches(11.5))
note(s, "Upload -> SHA-256 -> unique name -> store -> verify. 83 original hashes matched after every phase; the schema is additive only.")

# 9 Security
s = base("Security Design", 9)
bullets(s, ["Login with scrypt password hash in gitignored local auth file",
            "Viewer role is read-only",
            "CSRF token required on every POST (403 on failure)",
            "Safe path resolver blocks directory traversal",
            "SECRET_KEY and API keys come from environment variables",
            "Audit log records login and security events",
            "External enrichment is opt-in and disabled by default",
            "Honest scope: local hardening, not hack-proof or court-certified"], 1.0, 1.5, 11.3, 5.3)
note(s, "Security claims are deliberately limited to what the code implements and tests verified.")

# 10 Advanced modules
s = base("Advanced Modules", 10)
bullets(s, ["Threat Intel: local heuristics, risk score, optional VirusTotal",
            "IP Intel: literal IPs found in evidence text; no visitor inference",
            "AI Assistant: default OFF, provider-agnostic, grounded in DB facts",
            "Cases: link multiple evidence items and record custody events",
            "Multi-device: shared domains across case evidence",
            "Reports: PDF with hashes, timeline, findings and limitations",
            "Audit: security-relevant events in a queryable table"], 1.0, 1.5, 11.3, 5.3)
note(s, "VirusTotal, geolocation and AI provider calls are optional, key-configurable and were not live-tested.")

# 11 Demo 1 dashboard
s = base("Demo - Dashboard", 11, "Counters, filters, timeline and recent records (dummy data)")
s.shapes.add_picture(str(SCR / "fig_dashboard.png"), Inches(0.55), Inches(1.5), width=Inches(12.2))
note(s, "Screenshot captured from an isolated dummy DB at 1920x1080. A narrow filter panel remains a known UI limitation.")

# 12 Demo 2 timeline
s = base("Demo - Timeline", 12, "Chronological buckets with sample URLs (dummy data)")
s.shapes.add_picture(str(SCR / "fig_timeline.png"), Inches(0.55), Inches(1.5), width=Inches(12.2))
note(s, "Timeline view built from the same dummy working set; no real browsing data appears in the screenshot.")

# 13 Testing
s = base("Testing Results", 13, "Real Chromium, isolated test database")
rows = [["Phase", "Focus", "Result"],
        ["P1", "Core + API", "23/23 UI + 9/9 API"],
        ["P2", "Cases", "8/8"], ["P3", "Threat", "5/5"],
        ["P4", "IP Intel", "4/4"], ["P5", "Assistant", "3/3"],
        ["P6", "Comparison", "4/4"], ["P7", "Reports", "5/5"],
        ["P8", "Security", "29/29"], ["P9", "Final regression", "40/40"]]
tb = s.shapes.add_table(len(rows), 3, Inches(0.9), Inches(1.5), Inches(11.4), Inches(5.0)).table
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        c = tb.cell(i, j); c.text = v
        for p in c.text_frame.paragraphs:
            p.font.size = Pt(14); p.font.bold = i == 0 or i == len(rows)-1; p.font.color.rgb = NAVY
note(s, "Phase counts are not summed into a grand total; the final regression 40/40 is the authoritative end-to-end result.")

# 14 Limitations and future
s = base("Limitations and Future Scope", 14)
txt(s, "Limitations", 1.0, 1.45, 5.4, 0.4, 19, NAVY, True)
bullets(s, ["Optional APIs not live-tested", "No SECRET_KEY -> logout on restart",
            "Single-user; filter panel clips on smaller screens",
            "Dashboard counters use different scopes",
            "Baseline change 212/496 awaits owner decision"], 1.0, 1.9, 5.5, 4.6, 15, 6)
txt(s, "Future scope", 6.9, 1.45, 5.4, 0.4, 19, NAVY, True)
bullets(s, ["Responsive layout", "Signed custody export", "Per-case access control",
            "Independent hash verifier", "Consent-based live enrichment"], 6.9, 1.9, 5.4, 4.6, 15, 6)
note(s, "The tool is described as forensic-style investigation support, not court-admissible or hack-proof.")

# 15 Conclusion / Q&A
s = base("Conclusion & Q&A", 15, "Questions welcome")
bullets(s, ["Local forensic-style support tool built from a flawed prototype",
            "Read-only acquisition, SHA-256 preservation, additive schema",
            "Baseline re-verified after every phase; final regression 40/40",
            "Step 1 change fully documented; decision pending",
            "Optional integrations and responsive UI left as future work"], 1.0, 1.6, 11.3, 4.8)
txt(s, "Thank you.", 1.0, 6.2, 11.3, 0.5, 24, BLUE, True, PP_ALIGN.CENTER)
note(s, "Close with the honest status: working tool, documented limitations, no overclaim.")

out = DOCS / "Project_Presentation.pptx"
prs.save(str(out))
print("slides:", len(prs.slides.__iter__.__self__._sldIdLst), "saved:", out, out.stat().st_size)
