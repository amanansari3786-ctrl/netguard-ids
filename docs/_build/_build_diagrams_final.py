# -*- coding: utf-8 -*-
"""Rebuild the three diagrams from verified project facts. Output: docs/figures/*.png only."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
OUT = ROOT / "docs/figures"
OUT.mkdir(parents=True, exist_ok=True)
FB, FA = "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"
NAVY, TEAL, GREY = (31, 53, 100), (0, 128, 152), (92, 102, 118)
LIGHT, PALE, WHITE, BORDER = (235, 242, 251), (247, 250, 253), (255, 255, 255), (182, 199, 220)

def f(sz, bold=False):
    return ImageFont.truetype(FB if bold else FA, sz)

def panel(d, box, title, lines, body_size=15, title_size=17, fill=WHITE):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=9, fill=fill, outline=BORDER, width=2)
    d.rounded_rectangle((x0, y0, x1, y0 + 36), radius=9, fill=NAVY)
    d.rectangle((x0, y0 + 24, x1, y0 + 36), fill=NAVY)
    d.text((x0 + 13, y0 + 7), title, font=f(title_size, True), fill=WHITE)
    font = f(body_size)
    y = y0 + 46
    for line in lines:
        d.text((x0 + 16, y), line, font=font, fill=NAVY)
        y += body_size + 9

def arrow_down(d, x, y1, y2):
    d.line((x, y1, x, y2 - 10), fill=TEAL, width=3)
    d.polygon([(x - 7, y2 - 11), (x + 7, y2 - 11), (x, y2)], fill=TEAL)

def arrow_right(d, x1, x2, y):
    d.line((x1, y, x2 - 10, y), fill=TEAL, width=3)
    d.polygon([(x2 - 11, y - 7), (x2 - 11, y + 7), (x2, y)], fill=TEAL)

# ---------------- architecture.png ----------------
W, H = 1400, 980
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 28), "Browser History Forensics - System Architecture", font=f(30, True), fill=NAVY)
d.text((42, 72), "Local forensic-style investigation support tool (Flask + SQLite, read-only acquisition)", font=f(16), fill=GREY)
layers = [
    ("1  DATA SOURCES", ["Browser profiles (read-only): Firefox, Chrome, Edge, Brave", "CSV / JSON evidence uploads", "No automatic visits to observed URLs"], LIGHT),
    ("2  FLASK WEB LAYER", ["Dashboard / upload / investigate / timeline / evidence", "Cases, threats, IP intel, assistant, reports, audit", "Login (scrypt), roles, CSRF guard, safe download path"], WHITE),
    ("3  CORE MODULES", ["store / timeline / forensics / duplicates / sessions", "custody / threat_intel / ip_intel / ai_assistant", "multidevice / forensic_report / csrf / audit"], LIGHT),
    ("4  STORAGE", ["evidence.db (12 tables) + browser_history_store.db (2 tables)", "uploads/ originals preserved under unique timestamped names", "Local Chart.js bundle; no CDN dependency"], WHITE),
]
ys = [122, 320, 518, 716]
for (title, lines, fill), y in zip(layers, ys):
    panel(d, (60, y, 1340, y + 152), title, lines, body_size=16, fill=fill)
for i in range(3):
    arrow_down(d, 700, ys[i] + 152, ys[i + 1])
d.text((40, 910), "Integrity: SHA-256 per file and per record; additive-only schema changes; baseline verified read-only", font=f(15), fill=GREY)
im.save(OUT / "architecture.png")

# ---------------- er_diagram.png (from sqlite_master) ----------------
W, H = 1400, 1160
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 26), "Database Design - Entity Relationship Diagram", font=f(30, True), fill=NAVY)
d.text((42, 68), "14 real tables from sqlite_master: evidence.db (12) + browser_history_store.db (2)", font=f(16), fill=GREY)

def entity(box, name, cols):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=8, fill=WHITE, outline=BORDER, width=2)
    d.rectangle((x0, y0, x1, y0 + 31), fill=NAVY)
    d.text((x0 + 10, y0 + 6), name, font=f(15, True), fill=WHITE)
    y = y0 + 39
    for c in cols:
        d.text((x0 + 12, y), c, font=f(13), fill=NAVY if "(PK)" in c else GREY)
        y += 21

C1, C2, C3 = (60, 430), (545, 935), (1045, 1340)
rows = [130, 320, 510, 700, 890]
col1 = [
    ("urls  [legacy store]", ["id (PK)", "url, title", "source_browser, source_profile"]),
    ("visits  [legacy store]", ["id (PK)", "url_id (FK -> urls.id)", "visit_time, domain"]),
    ("analysis_sessions", ["token (PK)", "records_json, source_json", "created_at"]),
    ("threat_findings", ["id (PK)", "indicator, kind, source", "risk_score, verdict", "reasons_json, checked_at"]),
    ("investigators", ["username (PK)", "role, created_at"]),
]
col2 = [
    ("evidence", ["id (PK)", "source_type, browser_name", "original_name, file_path", "sha256, total_records"]),
    ("evidence_records", ["id (PK)", "evidence_id (FK -> evidence.id)", "url, title, timestamp", "domain, record_hash"]),
    ("ip_findings", ["ip (PK)", "source, country, asn, isp", "note, checked_at"]),
    ("ai_interactions", ["id (PK)", "question, facts_digest", "response, status", "created_at"]),
    ("audit_log", ["id (PK)", "timestamp, actor", "action, detail"]),
]
col3 = [
    ("cases", ["case_id (PK)", "title, status", "investigator, notes"]),
    ("case_evidence", ["case_id (PK, FK)", "evidence_id (PK, FK)", "linked_at"]),
    ("custody_log", ["id (PK)", "evidence_id, case_id", "action, actor, detail", "timestamp"]),
    ("case_notes", ["id (PK)", "case_id (FK)", "author, note", "created_at"]),
]
for items, (x0, x1) in zip((col1, col2, col3), (C1, C2, C3)):
    for (name, cols), y in zip(items, rows[:len(items)]):
        entity((x0, y, x1, y + 150), name, cols)
for x, a, b in [((C1[0]+C1[1])//2, rows[0]+150, rows[1]),
                ((C2[0]+C2[1])//2, rows[0]+150, rows[1]),
                ((C3[0]+C3[1])//2, rows[0]+150, rows[1])]:
    d.line((x, a, x, b), fill=TEAL, width=3)
d.line((C2[1], rows[1]+75, C3[0], rows[1]+75), fill=TEAL, width=3)
d.text((40, 1115), "PK = primary key    FK = foreign key    [legacy store] = browser_history_store.db", font=f(14), fill=GREY)
im.save(OUT / "er_diagram.png")

# ---------------- integrity_flow.png ----------------
W, H = 1400, 430
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 26), "Forensic Integrity Flow", font=f(30, True), fill=NAVY)
d.text((42, 68), "SHA-256 preservation and read-only baseline verification", font=f(16), fill=GREY)
steps = [
    ("1  UPLOAD", ["CSV / JSON evidence file", "POST / dashboard form"]),
    ("2  HASH", ["SHA-256 of exact bytes", "computed once"]),
    ("3  UNIQUE NAME", ["UTC stamp + hash prefix", "no silent overwrite"]),
    ("4  STORE", ["original in uploads/", "evidence + record rows"]),
    ("5  VERIFY", ["83-hash baseline manifest", "originals unchanged"]),
]
bw = 232
for i, (title, lines) in enumerate(steps):
    x = 40 + i * 268
    panel(d, (x, 155, x + bw, 322), title, lines, body_size=14, title_size=16, fill=WHITE if i % 2 else LIGHT)
    if i < 4:
        arrow_right(d, x + bw, x + 268, 238)
d.text((40, 372), "Read-only investigation: 83/83 original hashes matched; legacy store 35 urls / 357 visits unchanged", font=f(15), fill=GREY)
im.save(OUT / "integrity_flow.png")

for p in sorted(OUT.glob("*.png")):
    print(p.name, p.stat().st_size, Image.open(p).size)
