# -*- coding: utf-8 -*-
"""Build presentation-style 1280x720 slides: title + explanation points + REAL app screenshot."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
CAP = ROOT / "presentation_captures"
OUT = ROOT / "presentation_slides"; OUT.mkdir(exist_ok=True)
W, H = 1280, 720
try:
    F_TITLE = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 30)
    F_SUB   = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 19)
    F_BULLET= ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    F_STEP  = ImageFont.truetype("C:/Windows/Fonts/segoeb.ttf", 16)
except Exception:
    F_TITLE = F_SUB = F_BULLET = F_STEP = ImageFont.load_default()

# (image, step label, title, 2-3 explanation bullets)
SLIDES = [
 ("00_login.png", "STEP 1  ·  LOGIN", "Secure Login & Role-Based Access",
  ["Application login screen with admin credentials.",
   "Every page is protected — no data without authentication.",
   "Audit log records every login event."]),
 ("01_dashboard_empty.png", "STEP 2  ·  DASHBOARD", "Dashboard Before Import",
  ["Clean dashboard: upload area, filters, stats and tables.",
   "Search by keyword, date range, domain and browser.",
   "Nothing is fabricated — every counter comes from real data."]),
 ("02_dashboard_uploaded.png", "STEP 3  ·  UPLOAD EVIDENCE", "Upload CSV / JSON — Original Preserved",
  ["Real CSV uploaded; original file stored byte-for-byte in uploads/.",
   "SHA-256 hash generated to prove integrity of the evidence.",
   "5 records imported; time range 2026-11-20 → 2026-11-21."]),
 ("03_investigate.png", "STEP 4  ·  INVESTIGATE", "Search & Filter Records",
  ["Keyword search 'example' filters matching URLs instantly.",
   "Date, domain, browser and profile filters work together.",
   "Results include URL, title, domain, browser and timestamp."]),
 ("04_timeline.png", "STEP 5  ·  TIMELINE", "Chronological Activity Timeline",
  ["Records grouped by day/hour with a live bar chart.",
   "Shows 2026-11-20 and 2026-11-21 buckets with sample URLs.",
   "Helps an investigator spot patterns in browsing activity."]),
 ("05_browsers.png", "STEP 6  ·  BROWSER IMPORT", "Local Browser History — Read Only",
  ["Auto-detects Firefox, Chrome, Edge and Brave profiles.",
   "Reads native SQLite history via a safe temporary copy.",
   "Original browser databases are NEVER modified."]),
 ("06_evidence.png", "STEP 7  ·  EVIDENCE", "Evidence Vault with SHA-256",
  ["Every uploaded file keeps its hash, size and source.",
  "Chain of custody records who handled which evidence.",
  "Duplicate hashes flagged; originals always preserved."]),
 ("07_cases.png", "STEP 8  ·  CASES", "Case Management",
  ["Create and track investigation cases with status.",
  "Attach evidence records to a case for reporting.",
  "Case notes and custody entries stay linked together."]),
 ("08_reports.png", "STEP 9  ·  REPORTS", "Forensic Report Export",
  ["One click: PDF, CSV and JSON reports from real DB data.",
  "PDF includes inventory, hashes, timeline and methodology.",
  "Case filter lets you export only selected evidence."]),
 ("09_audit.png", "STEP 10  ·  AUDIT", "Security Audit Log",
  ["Login and rejected-CSRF events recorded locally.",
  "Shows timestamp, actor, action and detail.",
  "Supports accountability and tamper visibility."]),
 ("10_ipintel.png", "STEP 11  ·  IP INTEL", "IP & Threat Intelligence (Opt-In)",
  ["Reserved documentation IP range used in this demo.",
  "Findings are clearly labelled; offline mode by default.",
  "No external API needed for normal operation."]),
 ("11_team.png", "STEP 12  ·  TEAM", "Team & Roles",
  ["Documented investigator roles and responsibilities.",
  "Explains workflow from acquisition to reporting.",
  "Useful for college submission and viva explanation."]),
]

for i, (img, step, title, bullets) in enumerate(SLIDES):
    canvas = Image.new("RGB", (W, H), "#0b1220")
    d = ImageDraw.Draw(canvas)
    # header
    d.rectangle((0,0,W,96), fill="#0f1d33")
    d.rectangle((0,96,W,100), fill="#3b82f6")
    d.text((26,14), step, font=F_STEP, fill="#60a5fa")
    d.text((26,42), title, font=F_TITLE, fill="#ffffff")
    # left explanation panel
    d.rounded_rectangle((22,120,588,698), radius=14, fill="#111f36", outline="#1e3a5f", width=2)
    d.text((44,142), "Kya ho raha hai:", font=F_SUB, fill="#93c5fd")
    y = 190
    for b in bullets:
        d.ellipse((48,y+7,58,y+17), fill="#3b82f6")
        # wrap text
        words, line, lines = b.split(), "", []
        for w in words:
            t = (line + " " + w).strip()
            if d.textlength(t, font=F_BULLET) > 480:
                lines.append(line); line = w
            else:
                line = t
        lines.append(line)
        for ln in lines:
            d.text((70,y), ln, font=F_BULLET, fill="#dbeafe")
            y += 26
        y += 22
    d.text((44,660), f"Browser History Forensics  •  Slide {i+1}/{len(SLIDES)}", font=F_STEP, fill="#64748b")
    # right screenshot panel
    src = Image.open(CAP/img).convert("RGB")
    sw, sh = src.size
    scale = min(636/sw, 548/sh)
    src = src.resize((int(sw*scale), int(sh*scale)), Image.LANCZOS)
    px = 612 + (636-src.width)//2
    py = 120 + (548-src.height)//2
    d.rounded_rectangle((610,118,W-22,690), radius=12, fill="#1e293b")
    canvas.paste(src, (px,py))
    out = OUT / f"{i:02d}.jpg"
    canvas.save(out, quality=90)
    print(out.name, out.stat().st_size)
print("SLIDES", len(SLIDES))
