# -*- coding: utf-8 -*-
"""Build v2 presentation slides (no Audit Log), 11 step slides + intro/outro."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
CAP=ROOT/"presentation_captures2"; OUT=ROOT/"presentation_slides2"; OUT.mkdir(exist_ok=True)
W,H=1280,720
F_TITLE=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",30)
F_SUB=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",19)
F_BULLET=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
F_STEP=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
SLIDES=[
 ("00_login.png","STEP 1  ·  LOGIN","Secure Login & Role-Based Access",
  ["Login screen with admin credentials.","Every page is blocked without authentication.","Roles: admin / investigator / viewer."]),
 ("01_dashboard_empty.png","STEP 2  ·  DASHBOARD","Dashboard Overview",
  ["Upload, filters, stats, timeline and records together.","No fabricated numbers — all counters from real DB.","Clean state before any import."]),
 ("02_dashboard_uploaded.png","STEP 3  ·  UPLOAD EVIDENCE","Upload CSV / JSON — SHA-256",
  ["Original file preserved byte-for-byte in uploads/.","SHA-256 fingerprint generated for integrity.","5 records; time range 20–21 November 2026."]),
 ("03_investigate.png","STEP 4  ·  INVESTIGATE","Search & Filter Records",
  ["Keyword search filters matching URLs instantly.","Date, domain, browser and profile filters.","Full URL, title, domain, browser and timestamp."]),
 ("04_timeline.png","STEP 5  ·  TIMELINE","Chronological Activity Timeline",
  ["Records grouped into day/hour buckets.","Live bar chart with sample URLs.","Reveals patterns and sequences of activity."]),
 ("05_browsers.png","STEP 6  ·  BROWSER IMPORT","Local Browser History — Read Only",
  ["Auto-detects Firefox, Chrome, Edge and Brave.","Reads native SQLite via a safe temporary copy.","Original browser databases are NEVER modified."]),
 ("06_evidence.png","STEP 7  ·  EVIDENCE","Evidence Vault with SHA-256",
  ["Every file keeps its hash, size, source and time.","Chain of custody tracks who handled evidence.","Duplicate hashes flagged; originals preserved."]),
 ("07_cases.png","STEP 8  ·  CASES","Case Management",
  ["Create and track investigation cases.","Link multiple evidence items and add notes.","Export a report for one selected case."]),
 ("08_reports.png","STEP 9  ·  REPORTS","Forensic Report Export",
  ["PDF, CSV and JSON export from real DB data.","PDF has inventory, hashes, timeline, methodology.","Dashboard export: CSV / PDF / JSON."]),
 ("09_ipintel.png","STEP 10  ·  IP INTEL","IP Intelligence — Evidence Derived",
  ["Only IP literals literally present in evidence.","Never invents an IP or visitor location.","Country lookup is opt-in and clearly labelled."]),
 ("10_team.png","STEP 11  ·  TEAM","Team & Roles",
  ["admin / investigator / viewer roles.","Defines who may change data or only view it.","Useful for viva and college submission."]),
]
for i,(img,step,title,bullets) in enumerate(SLIDES):
    canvas=Image.new("RGB",(W,H),"#0b1220"); d=ImageDraw.Draw(canvas)
    d.rectangle((0,0,W,96),fill="#0f1d33"); d.rectangle((0,96,W,100),fill="#3b82f6")
    d.text((26,14),step,font=F_STEP,fill="#60a5fa"); d.text((26,42),title,font=F_TITLE,fill="white")
    d.rounded_rectangle((22,120,588,698),radius=14,fill="#111f36",outline="#1e3a5f",width=2)
    d.text((44,142),"Kya ho raha hai:",font=F_SUB,fill="#93c5fd")
    y=190
    for b in bullets:
        d.ellipse((48,y+7,58,y+17),fill="#3b82f6")
        words,line,lines=b.split(),"",[]
        for w in words:
            t=(line+" "+w).strip()
            if d.textlength(t,font=F_BULLET)>480: lines.append(line); line=w
            else: line=t
        lines.append(line)
        for ln in lines: d.text((70,y),ln,font=F_BULLET,fill="#dbeafe"); y+=26
        y+=22
    d.text((44,660),f"Browser History Forensics  •  Slide {i+1}/{len(SLIDES)}",font=F_STEP,fill="#64748b")
    src=Image.open(CAP/img).convert("RGB"); sw,sh=src.size
    scale=min(636/sw,548/sh); src=src.resize((int(sw*scale),int(sh*scale)),Image.LANCZOS)
    d.rounded_rectangle((610,118,W-22,690),radius=12,fill="#1e293b")
    canvas.paste(src,(612+(636-src.width)//2,120+(548-src.height)//2))
    out=OUT/f"{i:02d}.jpg"; canvas.save(out,quality=90)
print("SLIDES",len(SLIDES))
