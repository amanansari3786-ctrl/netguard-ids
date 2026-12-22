# -*- coding: utf-8 -*-
"""Build a clean, professional PPT for the current Browser History Forensics project."""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
SHOT = ROOT / "report_screenshots_new"
OUT = ROOT / "College_Submission/Project_Presentation.pptx"

NAVY   = RGBColor(0x1F, 0x35, 0x64)
BLUE   = RGBColor(0x2E, 0x5B, 0xA8)
GREY   = RGBColor(0x50, 0x5A, 0x6B)
LIGHT  = RGBColor(0xF2, 0xF5, 0xFA)
WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
ACCENT = RGBColor(0x00, 0x8C, 0xA6)

prs = Presentation()
prs.slide_width  = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5

def box(slide, l, t, w, h, color, line=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(l), Inches(t), Inches(w), Inches(h))
    sh.fill.solid(); sh.fill.fore_color.rgb = color
    sh.line.fill.background() if line is None else None
    sh.shadow.inherit = False
    return sh

def text(slide, l, t, w, h, runs, align=PP_ALIGN.LEFT, size=18, color=GREY,
         bold=False, anchor=MSO_ANCHOR.TOP, spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    lines = runs if isinstance(runs, list) else [runs]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        p.space_after = Pt(7)
        r = p.add_run()
        r.text = line if isinstance(line, str) else line.get("text", "")
        r.font.size = Pt(line.get("size", size) if isinstance(line, dict) else size)
        r.font.bold = line.get("bold", bold) if isinstance(line, dict) else bold
        r.font.color.rgb = line.get("color", color) if isinstance(line, dict) else color
        r.font.name = "Calibri"
    return tb

def base(title, num, section="BROWSER HISTORY FORENSICS  |  CYBER INVESTIGATION PLATFORM"):
    s = prs.slides.add_slide(BLANK)
    box(s, 0, 0, SW, 7.5, WHITE)
    box(s, 0, 0, SW, 1.12, NAVY)
    box(s, 0, 1.12, SW, 0.06, ACCENT)
    text(s, 0.55, 0.22, 11.6, 0.50, title, size=26, bold=True, color=WHITE,
         anchor=MSO_ANCHOR.MIDDLE)
    text(s, 0.57, 0.79, 11.4, 0.24, section, size=9.5, color=RGBColor(0xC3,0xD2,0xEC))
    # footer rule + page number
    box(s, 0.55, 7.12, 12.2, 0.012, RGBColor(0xD8,0xDF,0xEA))
    text(s, 0.57, 7.16, 9.0, 0.22, "Aman Dhobi  |  Mangalayatan University, Surat  |  2026-27",
         size=9, color=GREY)
    text(s, 11.8, 7.16, 0.95, 0.22, f"{num:02d}", size=9, color=GREY, align=PP_ALIGN.RIGHT)
    return s

def content_slide(num, title, bullets):
    s = base(title, num)
    y = 1.55
    for item in bullets:
        if isinstance(item, tuple):  # (heading, [sub bullets])
            box(s, 0.62, y + 0.06, 0.10, 0.10, ACCENT)
            text(s, 0.85, y - 0.02, 11.6, 0.36, item[0], size=17.5, bold=True, color=NAVY)
            y += 0.40
            for sub in item[1]:
                text(s, 1.05, y, 11.2, 0.34, "•  " + sub, size=14.5, color=GREY)
                y += 0.37
            y += 0.12
        else:
            box(s, 0.62, y + 0.09, 0.09, 0.09, BLUE)
            text(s, 0.85, y, 11.6, 0.48, item, size=15.5, color=GREY)
            y += 0.46
    return s

def shot_slide(num, title, items):
    """items = list of (image file, caption) — 1, 2 or 3 images."""
    s = base(title, num)
    n = len(items)
    if n == 1:
        f, cap = items[0]
        from PIL import Image
        iw, ih = Image.open(SHOT/f).size
        scaled_h = 11.4 * ih / iw
        # light panel behind the image (added first so the picture sits on top)
        box(s, 0.85, 1.30, 11.6, min(scaled_h, 5.05) + 0.18, LIGHT)
        img = s.shapes.add_picture(str(SHOT / f), Inches(0.95), Inches(1.38), width=Inches(11.4))
        text(s, 0.95, min(6.45, 1.45 + scaled_h), 11.4, 0.45, cap,
             size=12, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    else:
        cols = 2 if n == 2 else 3
        w = 5.75 if n == 2 else 3.75
        gap = 0.55 if n == 2 else 0.35
        x0 = (SW - (cols*w + (cols-1)*gap)) / 2
        for i, (f, cap) in enumerate(items):
            x = x0 + i*(w+gap)
            pic = s.shapes.add_picture(str(SHOT/f), Inches(x), Inches(1.55), width=Inches(w))
            text(s, x, 1.60 + pic.height/914400, w, 0.55, cap, size=10.5,
                 bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    return s

# 1 — Title
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, SW, SH, WHITE)
box(s, 0, 0, SW, 3.05, NAVY)
box(s, 0, 3.05, SW, 0.09, ACCENT)
text(s, 1.0, 0.85, 11.3, 0.5, "PROJECT PRESENTATION", size=17, bold=True,
     color=RGBColor(0x9C,0xC2,0xF0))
text(s, 0.95, 1.45, 11.6, 1.3,
     "Browser History Forensics\nCyber Investigation Platform",
     size=38, bold=True, color=WHITE, spacing=1.05)
text(s, 1.0, 3.45, 11.3, 0.5, "A Flask-based, local digital-forensics investigation platform",
     size=19, color=NAVY)
text(s, 1.0, 4.25, 11.3, 1.4,
     ["Submitted by: Aman Dhobi  |  Cyber Security",
      "Mangalayatan University, Surat  |  Academic Year 2026-27",
      "Guide: Mayur Sir"],
     size=15, color=GREY, spacing=1.25)
box(s, 1.0, 6.55, 11.3, 0.012, RGBColor(0xD8,0xDF,0xEA))
text(s, 1.0, 6.65, 11.3, 0.3, "Educational forensic analysis only — original evidence never modified",
     size=11, color=GREY)

# 2 — Abstract
content_slide(2, "Abstract", [
  "Browser history is valuable digital evidence: visited URLs, page titles and timestamps.",
  "This project upgrades an existing Timeline Generator into a full cyber-investigation platform through ten additive phases.",
  "Read-only acquisition from six browsers (Chrome, Edge, Brave, Opera, Vivaldi, Firefox — including MSIX Firefox) plus CSV/JSON upload.",
  "Unified SQLite store with SHA-256 preservation, byte-for-byte file retention and chain-of-custody logging.",
  "Investigation cases, offline threat heuristics, IP intel, default-OFF AI assistant, multi-device compare, team roles and forensic reports.",
  "Fully local and Windows 10/11 portable: one-click launcher and PyInstaller EXE build.",
])

# 3 — Problem & objectives
content_slide(3, "Problem Statement & Objectives", [
  ("Problem", ["Raw browser history is fragmented across browsers, unstructured and hard to interpret.",
               "Manual review is slow, error-prone and lacks chronology.",
               "Evidence authenticity is questionable without hashing and an audit trail."]),
  ("Objectives", ["Read-only import from all major browsers; unified timeline, search and inclusive date filters.",
                  "Preserve evidence with SHA-256, custody log, CSRF protection and audit trail.",
                  "Add cases, threat/IP intel, opt-in AI, multi-device compare and forensic reporting."]),
])

# 4 — Tools
content_slide(4, "Tools & Technologies", [
  ("Backend", ["Python 3 + Flask (routes, blueprints, Jinja2), SQLite (evidence + legacy stores).",
               "Werkzeug scrypt password hashing; hashlib SHA-256 evidence integrity."]),
  ("Frontend & charts", ["HTML/CSS with bundled offline Chart.js — no CDN dependency.",
                         "Responsive dark-themed dashboard across all pages."]),
  ("Testing & reporting", ["Playwright (Chromium) real-UI regression on an isolated test DB.",
                           "pandas/openpyxl (CSV), ReportLab + fpdf2 (PDF), python-docx/python-pptx (docs)."]),
  ("Portability", ["PyInstaller spec for a standalone Windows EXE; .venv + start.bat one-click launcher."]),
])

# 5 — Methodology
content_slide(5, "Methodology — 10 Additive Phases", [
  "Phase 0: full audit of the original project; preserve baseline first.",
  "Phase 1: cleanup, auth/routes/CSRF/upload fixes, offline Chart.js, inclusive date filters.",
  "Phase 2: investigation cases + chain of custody.    Phase 3: offline threat intelligence.",
  "Phase 4: evidence-derived IP intel.    Phase 5: default-OFF AI investigation assistant.",
  "Phase 6: multi-device compare + team roles.    Phase 7: forensic PDF/CSV/JSON reports.",
  "Phase 8: CSRF enforcement + security audit log.    Phase 9: final regression + documentation.",
])

# 6 — Flow
content_slide(6, "System Flow", [
  "Start → Login (scrypt hash in gitignored auth.json) → Dashboard with DB-backed live statistics.",
  "Evidence acquisition: local browser read-only import (6 browsers) OR CSV/JSON upload.",
  "Parse + normalise timestamps (Chromium 1601 epoch, Firefox 1970 epoch) → unified SQLite store.",
  "SHA-256 of canonical records + original file preserved byte-for-byte in uploads/.",
  "Analysis: timeline / filters / duplicates / threat heuristics / IP intel / AI assistant (opt-in).",
  "Investigation: cases, custody log, notes, multi-device compare, team roles.",
  "Reporting: forensic PDF / CSV / JSON + legacy exports. Every POST is CSRF-checked and audit-logged.",
])

# 7 — Features
content_slide(7, "Key Features of the Upgraded Platform", [
  ("Acquisition & integrity", ["Six-browser detection incl. MSIX Firefox and per-user Brave.",
                               "SHA-256 verification, byte-for-byte preservation, custody log."]),
  ("Analysis", ["Statistics, inclusive date filters, duplicate detection, top domains, repeat visits.",
                "Offline threat heuristics; opt-in VirusTotal; evidence-derived IP intel."]),
  ("Investigation", ["Cases with evidence links and notes; multi-device comparison; team roles.",
                     "Default-OFF AI assistant grounded in local evidence facts."]),
  ("Reporting & security", ["Forensic PDF/CSV/JSON + legacy exports; CSRF on all POSTs; audit log."]),
])

# 8 — Screenshot section divider
s = prs.slides.add_slide(BLANK)
box(s, 0, 0, SW, SH, WHITE)
box(s, 0, 2.45, SW, 2.35, NAVY)
box(s, 0, 2.35, SW, 0.08, ACCENT)
text(s, 0, 3.0, SW, 0.8, "Live Application Screenshots", size=34, bold=True,
     color=WHITE, align=PP_ALIGN.CENTER)
text(s, 0, 3.85, SW, 0.5, "Captured from the running Flask application (isolated test database)",
     size=15, color=RGBColor(0xC3,0xD2,0xEC), align=PP_ALIGN.CENTER)
text(s, 0, 6.7, SW, 0.3, "Original evidence was never modified for these captures",
     size=11, color=GREY, align=PP_ALIGN.CENTER)

# 9–13 — screenshots
shot_slide(9, "Dashboard — Live Statistics & Analysis", [("fig2_dashboard_wide.png", "Dashboard: live DB-backed statistics, filters, activity timeline and records")])
shot_slide(10, "Browser Selection & Investigation Cases", [
    ("fig3_browsers.png", "Browser & Profile Selection — six browsers with detection status"),
    ("fig4_cases.png", "Investigation Cases list")])
shot_slide(11, "Threat Intelligence & AI Assistant", [
    ("fig5_threats.png", "Threat Intelligence dashboard"),
    ("fig6_assistant.png", "AI Assistant — default-OFF, grounded in local facts")])
shot_slide(12, "Forensic Reports & Security Audit Log", [
    ("fig7_reports.png", "Professional forensic report downloads"),
    ("fig8_audit.png", "Security Audit Log — local login and CSRF events")])
shot_slide(13, "IP Intelligence, Team Roles & Timeline", [
    ("fig9_intel.png", "IP Intelligence"),
    ("fig10_team.png", "Team & Roles"),
    ("fig11_timeline.png", "Investigation Timeline")])

# 14 — Results
content_slide(14, "Results — Verified From Real Databases", [
  "Protected baseline (never modified): 35 URLs, 357 visits, 210 evidence items, 495 records.",
  "83 original upload SHA-256 hashes: MATCH after every phase.",
  "Working DB today: 212 evidence items, 496 records, 69 audit-log events, 20 threat findings.",
  "Real UI regression: Phase 1 23/23 UI + 9/9 API; Phases 2–7 all pass; Phase 8 29/29; Phase 9 final 40/40.",
  "Live Firefox profile (MSIX path): 3,029 places / 4,642 visits, read-only import.",
  "Not tested with real keys: VirusTotal / IP geo / AI live calls — 'not configured' path verified instead.",
])

# 15 — Conclusion
content_slide(15, "Security, Limitations & Conclusion", [
  ("Security", ["CSRF on every POST, scrypt hashes, stable secret key, viewer role read-only, traversal blocked.",
                "No API keys stored; evidence never sent externally; security events audit-logged."]),
  ("Limitations", ["History is inherently incomplete; heuristics are observations, not proof.",
                   "AI output is unverified; analyse only data you are authorised to examine."]),
  ("Conclusion", ["Raw browser history becomes a navigable, integrity-preserving forensic platform.",
                  "Future work: deleted-history recovery, incognito detection, graphical case board, D3 timeline."]),
])

prs.save(str(OUT))
print("saved", OUT, "slides", len(prs.slides._sldIdLst), "bytes", OUT.stat().st_size)
