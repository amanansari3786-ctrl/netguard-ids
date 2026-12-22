# -*- coding: utf-8 -*-
"""Build docs/Project_Presentation.pptx - 15 slides, deliberate simple navy/teal design."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
FIG = ROOT / "docs/figures"
SC = FIG / "screens"
OUT = ROOT / "docs/Project_Presentation.pptx"

NAVY = RGBColor(31, 53, 100)
TEAL = RGBColor(0, 140, 166)
LIGHT = RGBColor(236, 242, 250)
GREY = RGBColor(90, 100, 115)
WHITE = RGBColor(255, 255, 255)
DARK = RGBColor(24, 35, 60)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def box(slide, l, t, w, h, color, radius=False):
    shp = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        Inches(l), Inches(t), Inches(w), Inches(h))
    shp.fill.solid(); shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    return shp

def text(slide, l, t, w, h, lines, size=18, color=DARK, bold=False, align=PP_ALIGN.LEFT, font="Arial", spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = Inches(0.05); tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.02); tf.margin_bottom = Inches(0.02)
    for i, item in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item if isinstance(item, str) else item[0]
        p.alignment = align
        p.font.size = Pt(item[1] if isinstance(item, tuple) else size)
        p.font.bold = bold or (isinstance(item, tuple) and len(item) > 2 and item[2])
        p.font.name = font
        p.font.color.rgb = color
        p.space_after = Pt(6)
        p.line_spacing = spacing
    return tb

def base(title, n, section=""):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, 13.333, 1.05, NAVY)
    box(s, 0, 1.05, 13.333, 0.055, TEAL)
    text(s, 0.55, 0.18, 11.4, 0.7, [title], size=27, color=WHITE, bold=True)
    if section:
        text(s, 9.6, 0.36, 3.1, 0.4, [section], size=12, color=RGBColor(170, 200, 230), align=PP_ALIGN.RIGHT)
    box(s, 0, 7.12, 13.333, 0.38, LIGHT)
    text(s, 0.55, 7.16, 8.0, 0.28, ["Browser History Forensics - Forensic-style investigation support tool"], size=10, color=GREY)
    text(s, 11.8, 7.16, 0.9, 0.28, [f"{n}/15"], size=10, color=GREY, align=PP_ALIGN.RIGHT)
    return s

def bullets_slide(title, n, section, items, two_col=False):
    s = base(title, n, section)
    if two_col:
        half = (len(items) + 1) // 2
        for col, chunk in enumerate([items[:half], items[half:]]):
            x = 0.7 + col * 6.2
            box(s, x, 1.45, 5.75, 5.4, WHITE, radius=True)
            text(s, x + 0.3, 1.75, 5.15, 5.0,
                 [("• " + it, 16) for it in chunk], color=DARK)
    else:
        box(s, 0.7, 1.45, 11.9, 5.4, WHITE, radius=True)
        text(s, 1.0, 1.8, 11.2, 4.9, [("• " + it, 17) for it in items], color=DARK)
    return s

def fig_slide(title, n, section, img, caption, max_w=11.0, max_h=5.0):
    s = base(title, n, section)
    iw, ih = Image.open(img).size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    x = (13.333 - w) / 2
    y = 1.45 + (5.25 - h) / 2
    box(s, x - 0.14, y - 0.14, w + 0.28, h + 0.28, LIGHT, radius=True)
    s.shapes.add_picture(str(img), Inches(x), Inches(y), Inches(w), Inches(h))
    text(s, 0.7, 6.78, 11.9, 0.3, [caption], size=11, color=GREY, align=PP_ALIGN.CENTER)
    return s

def shots_slide(title, n, section, shots):
    s = base(title, n, section)
    cols = len(shots)
    total_w = 12.0
    gap = 0.25
    w = (total_w - gap * (cols - 1)) / cols
    for i, (fn, cap) in enumerate(shots):
        x = 0.67 + i * (w + gap)
        iw, ih = Image.open(SC / fn).size
        hh = 4.55
        ww = min(w, hh * iw / ih)
        pic_h = ww * ih / iw
        py = 1.55 + (hh - pic_h) / 2
        box(s, x - 0.07, py - 0.07, ww + 0.14, pic_h + 0.14, LIGHT, radius=True)
        s.shapes.add_picture(str(SC / fn), Inches(x + (w - ww)/2), Inches(py), Inches(ww), Inches(pic_h))
        text(s, x - 0.1, 6.35, w + 0.2, 0.5, [cap], size=11, color=DARK, align=PP_ALIGN.CENTER)
    return s

# 1 Title
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, 13.333, 7.5, NAVY)
box(s, 0, 4.85, 13.333, 0.08, TEAL)
text(s, 0.9, 1.5, 11.5, 1.6, [("Browser History Forensics Platform", 40, True)], color=WHITE)
text(s, 0.95, 3.2, 11.0, 0.8, [("A Local Forensic-Style Investigation Support Tool", 22)], color=RGBColor(170, 210, 230))
text(s, 0.95, 5.2, 11.0, 1.4, [("Aman Dhobi", 20, True), ("Mangalayatan University, Surat  |  Academic Year 2026-27", 15)], color=WHITE)

# 2 Problem
bullets_slide("Problem Statement", 2, "WHY",
 ["Browser history is scattered across different browser databases and formats.",
  "Manual inspection is slow and varies from browser to browser.",
  "Original evidence can be silently modified during handling.",
  "No built-in way to preserve proof that evidence was not altered.",
  "Phase 0 audit found broken routes, date-filter bugs, upload overwrite and no access control."], two_col=False)

# 3 Objectives
bullets_slide("Objectives", 3, "WHY",
 ["Acquire browser history read-only from multiple browsers.",
  "Preserve uploads with SHA-256 and unique timestamped filenames.",
  "Search, filter and build chronological timelines.",
  "Detect duplicates without deleting any record.",
  "Manage cases with a chain-of-custody log.",
  "Export PDF, CSV and JSON reports.",
  "Verify the protected baseline after every phase."], two_col=True)

# 4 Existing Issues
bullets_slide("Existing Issues (Phase 0)", 4, "WHY",
 ["Route collision on '/' made one view unreachable.",
  "End-date filter used startswith() and never matched same-day times.",
  "Re-upload with the same name overwrote the preserved original.",
  "No authentication, roles or CSRF; hardcoded secret key.",
  "Path traversal possible on download and preserve endpoints.",
  "Cookie session overflowed on large histories.",
  "Charts required a CDN and failed offline."], two_col=True)

# 5 Architecture
fig_slide("System Architecture", 5, "DESIGN", FIG / "architecture.png",
          "35 URL rules | Flask + core modules + two SQLite databases | offline Chart.js")

# 6 Tech stack
bullets_slide("Technology Stack", 6, "DESIGN",
 ["Python 3 + Flask 3.1.3 + Jinja2 templates.",
  "SQLite: evidence.db (12 tables) + browser_history_store.db (2 tables).",
  "HTML/CSS dark theme with locally bundled Chart.js 4.4.0.",
  "Playwright Chromium for real-browser UI regression.",
  "ReportLab for PDF export; CSV and JSON exporters.",
  "python-docx / python-pptx for documentation.",
  "PyInstaller spec for optional standalone packaging."], two_col=True)

# 7 Core features
bullets_slide("Core Features", 7, "FEATURES",
 ["Dashboard with database-backed live statistics.",
  "CSV/JSON upload + read-only local browser import.",
  "Timeline with hour/day/week/month buckets.",
  "Search, inclusive date filters and read-only duplicate groups.",
  "Evidence list/detail with SHA-256 values.",
  "Cases, notes, status and chain-of-custody events.",
  "PDF / CSV / JSON forensic report export.",
  "Single-user login, roles, CSRF and audit log."], two_col=True)

# 8 Forensic integrity
fig_slide("Forensic Integrity Flow", 8, "FEATURES", FIG / "integrity_flow.png",
          "SHA-256 per file and record | unique timestamped names | additive schema | 83-hash baseline")

# 9 Security
bullets_slide("Security Design", 9, "FEATURES",
 ["Single-user login with scrypt password hashing.",
  "Roles: admin (full), investigator, viewer (read-only).",
  "CSRF token on every POST; missing/invalid token returns 403.",
  "Safe path resolver blocks traversal on download/preserve.",
  "Secrets live in environment variables, never in code.",
  "Security events recorded in a local audit log.",
  "Not '100% secure' - intended for a controlled lab environment."], two_col=False)

# 10 Advanced modules
bullets_slide("Advanced Modules", 10, "MODULES",
 ["Threat Intel: offline heuristics; VirusTotal opt-in by API key.",
  "IP Intel: IP literals derived from evidence; opt-in country lookup.",
  "AI Assistant: OFF by default; provider-agnostic; evidence files never sent.",
  "Multi-device: cross-evidence timeline comparison via shared domains.",
  "Roles & team management with viewer read-only guard.",
  "Professional forensic reports (PDF/CSV/JSON).",
  "Audit log of security-relevant actions."], two_col=True)

# 11-12 Demo shots
shots_slide("Demo - Dashboard & Browser Import", 11, "DEMO",
            [("fig_dashboard.png", "Dashboard with DB-backed statistics"),
             ("fig_browsers.png", "Read-only browser/profile import")])
shots_slide("Demo - Cases & Threat Intel", 12, "DEMO",
            [("fig_cases.png", "Cases & chain of custody"),
             ("fig_threats.png", "Threat Intel - offline state")])

# 13 Testing results
s = base("Testing Results", 13, "VERIFY")
box(s, 0.7, 1.45, 11.9, 5.4, WHITE, radius=True)
rows = [
 ("Phase 1 UI / API", "23/23  |  9/9"),
 ("Phase 2 / 3 / 4", "8/8  |  5/5  |  4/4"),
 ("Phase 5 / 6 / 7", "3/3  |  4/4  |  5/5"),
 ("Phase 8", "29/29"),
 ("Final regression", "40/40"),
 ("Not live-tested", "VirusTotal / AI / IP lookup (no API keys)"),
]
for i, (k, v) in enumerate(rows):
    y = 1.85 + i * 0.75
    box(s, 1.0, y, 5.2, 0.55, LIGHT, radius=True)
    box(s, 6.35, y, 5.9, 0.55, LIGHT, radius=True)
    text(s, 1.2, y + 0.08, 4.9, 0.4, [k], size=15, color=DARK, bold=True)
    text(s, 6.55, y + 0.08, 5.5, 0.4, [v], size=15, color=NAVY)
text(s, 0.9, 6.45, 11.5, 0.4, ["Phase suites overlap with the final regression - no grand total is reported."], size=11, color=GREY)

# 14 Limitations & Future Scope
bullets_slide("Limitations & Future Scope", 14, "CLOSE",
 ["Limitations: live VirusTotal/AI/IP-lookup calls not tested (no keys).",
  "Without FORENSICS_SECRET_KEY, restart logs users out.",
  "Single-user credential store; no multi-account registration.",
  "Browser history is incomplete by nature (deletions, private mode).",
  "AI output is unverified; heuristic findings are observations, not proof.",
  "Future: deleted-history recovery, incognito detection, D3 timeline, deeper correlation.",
  "Educational use only - no court-admissibility or '100% secure' claim."], two_col=True)

# 15 Conclusion + Q&A
s = base("Conclusion & Q&A", 15, "CLOSE")
box(s, 0.7, 1.45, 11.9, 4.0, WHITE, radius=True)
text(s, 1.1, 1.9, 11.1, 3.3,
 [("Nine phases of additive development addressed all critical Phase 0 issues.", 19),
  ("Cases, custody, threat/IP intel, optional AI, reports and security hardening were added.", 19),
  ("Protected baseline verified unchanged: 35 URLs / 357 visits / 210 evidence / 495 records / 83 hashes.", 19),
  ("Delivered as a forensic-style investigation support tool with documented limitations.", 19)], color=DARK, spacing=1.3)
box(s, 3.6, 5.8, 6.1, 0.9, TEAL, radius=True)
text(s, 3.7, 5.98, 5.9, 0.55, [("Questions?", 26, True)], color=WHITE, align=PP_ALIGN.CENTER)

prs.save(OUT)
print("SAVED", OUT, OUT.stat().st_size, "bytes, slides:", len(prs.slides._sldIdLst))
