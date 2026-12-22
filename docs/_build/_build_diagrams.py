# -*- coding: utf-8 -*-
"""Build clean diagrams for the project report. Output: docs/figures/*.png"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
OUT = ROOT / "docs/figures"
OUT.mkdir(parents=True, exist_ok=True)

FONT = "C:/Windows/Fonts/arial.ttf"
FONT_B = "C:/Windows/Fonts/arialbd.ttf"
NAVY = (31, 53, 100)
TEAL = (0, 140, 166)
LIGHT = (236, 242, 250)
PALE = (247, 250, 253)
GREY = (90, 100, 115)
WHITE = (255, 255, 255)
BORDER = (180, 196, 216)

def f(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)

def text_center(d, box, lines, size, color=NAVY, bold=False, gap=6):
    x0, y0, x1, y1 = box
    font = f(size, bold)
    heights = [d.textbbox((0, 0), ln, font=font)[3] - d.textbbox((0, 0), ln, font=font)[1] for ln in lines]
    total = sum(heights) + gap * (len(lines) - 1)
    y = y0 + (y1 - y0 - total) / 2
    for ln, h in zip(lines, heights):
        w = d.textlength(ln, font=font)
        d.text(((x0 + x1 - w) / 2, y), ln, font=font, fill=color)
        y += h + gap

def panel(d, box, title, lines, fill=WHITE, edge=BORDER, title_size=18, body_size=13):
    d.rounded_rectangle(box, radius=10, fill=fill, outline=edge, width=2)
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y0 + 34), radius=10, fill=NAVY)
    d.rectangle((x0, y0 + 22, x1, y0 + 34), fill=NAVY)
    d.text((x0 + 12, y0 + 6), title, font=f(title_size, True), fill=WHITE)
    text_center(d, (x0 + 8, y0 + 40, x1 - 8, y1 - 6), lines, body_size, NAVY)

def arrow_down(d, x, y1, y2, color=TEAL):
    d.line((x, y1, x, y2 - 10), fill=color, width=3)
    d.polygon([(x - 7, y2 - 11), (x + 7, y2 - 11), (x, y2)], fill=color)

def arrow_right(d, x1, x2, y, color=TEAL):
    d.line((x1, y, x2 - 10, y), fill=color, width=3)
    d.polygon([(x2 - 11, y - 7), (x2 - 11, y + 7), (x2, y)], fill=color)

# ---------------- 1. Architecture ----------------
W, H = 1400, 960
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 30), "Browser History Forensics - System Architecture", font=f(30, True), fill=NAVY)
d.text((42, 72), "Local forensic-style investigation support tool (Flask + SQLite)", font=f(16), fill=GREY)

cols = [(60, 1340)]
layers = [
    ("1  DATA SOURCES", ["Local browser profiles: Chrome, Edge, Firefox, Brave", "CSV / JSON evidence uploads", "Read-only acquisition; no automatic URL visits"], LIGHT),
    ("2  FLASK WEB LAYER  (35 URL rules)", ["Dashboard, upload, investigate, timeline, evidence, reports", "Cases, threat intel, IP intel, assistant, team, audit", "Login (scrypt), roles, CSRF guard, safe download path"], WHITE),
    ("3  CORE MODULES", ["store / timeline / duplicates / analysis_sessions", "custody / threat_intel / ip_intel / ai_assistant", "multidevice / forensic_report / csrf / audit"], LIGHT),
    ("4  STORAGE", ["evidence.db (12 tables) - evidence, records, cases, findings, audit", "browser_history_store.db (2 tables) - urls, visits", "uploads/ preserved originals (unique timestamped names)"], WHITE),
]
ys = [130, 330, 530, 730]
for (title, lines, fill), y in zip(layers, ys):
    panel(d, (60, y, 1340, y + 150), title, lines, fill=fill, title_size=17, body_size=15)
for i in range(3):
    arrow_down(d, 700, ys[i] + 150, ys[i + 1])
d.text((40, 916), "Offline Chart.js bundled locally  |  SHA-256 preservation  |  No evidence files sent to external services", font=f(14), fill=GREY)
im.save(OUT / "architecture.png")

# ---------------- 2. ER diagram ----------------
W, H = 1400, 1050
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 26), "Database Design - Entity Relationship Diagram", font=f(30, True), fill=NAVY)
d.text((42, 68), "14 tables total: evidence.db (12) + browser_history_store.db (2) - from sqlite_master", font=f(16), fill=GREY)

def entity(box, name, cols, fill=WHITE):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=8, fill=fill, outline=BORDER, width=2)
    d.rectangle((x0, y0, x1, y0 + 30), fill=NAVY)
    d.text((x0 + 10, y0 + 5), name, font=f(15, True), fill=WHITE)
    y = y0 + 36
    for c in cols:
        d.text((x0 + 10, y), c, font=f(13), fill=NAVY if c.endswith("(PK)") else GREY)
        y += 19

# Layout: two columns of related clusters, singles at bottom
entity((60, 120, 430, 280), "urls  [browser_history_store.db]", ["url_id (PK)", "url, title, domain", "visit_count"])
entity((60, 330, 430, 510), "visits  [browser_history_store.db]", ["visit_id (PK)", "url_id (FK -> urls)", "timestamp, browser"])
entity((560, 120, 950, 300), "evidence  [evidence.db]", ["id (PK)", "source_type, browser_name", "original_name, file_path", "sha256, import_timestamp"])
entity((560, 350, 950, 560), "evidence_records  [evidence.db]", ["id (PK)", "evidence_id (FK -> evidence)", "url, domain, timestamp", "record_hash"])
entity((1070, 120, 1340, 300), "cases", ["case_id (PK)", "title, status", "investigator, notes"])
entity((1070, 350, 1340, 510), "case_evidence", ["case_id (FK -> cases)", "evidence_id (FK -> evidence)", "linked_at"])
entity((1070, 560, 1340, 720), "custody_log", ["id (PK)", "evidence_id (FK)", "case_id (FK), action", "actor, timestamp"])
entity((1070, 765, 1340, 900), "case_notes", ["id (PK)", "case_id (FK)", "note, author, created_at"])

entity((60, 570, 430, 720), "analysis_sessions", ["token (PK)", "records_json, source_json", "created_at"])
entity((60, 765, 430, 900), "threat_findings", ["id (PK)", "indicator (unique)", "kind, verdict, created_at"])
entity((560, 615, 950, 760), "ip_findings", ["id (PK)", "ip_literal, evidence_id (FK)", "country (opt-in), created_at"])
entity((560, 805, 950, 960), "ai_interactions", ["id (PK)", "question, facts_digest", "response, status, created_at"])
entity((60, 945, 430, 1030), "investigators", ["id (PK), username", "role, created_at"])
entity((560, 1005, 950, 1030), "audit_log", [])

# connectors (simple straight, behind labels drawn after)
def conn(p1, p2, color=TEAL):
    d.line((p1, p2), fill=color, width=2)

conn((245, 280), (245, 330))
conn((755, 300), (755, 350))
conn((950, 200), (1070, 200))
conn((950, 430), (1070, 430))
conn((950, 500), (1070, 640))

# audit_log needs a real box (was too short)
d.rounded_rectangle((560, 1000, 950, 1040), radius=8, fill=WHITE, outline=BORDER, width=2)
d.rectangle((560, 1000, 950, 1024), fill=NAVY)
d.text((570, 1004), "audit_log", font=f(14, True), fill=WHITE)
d.text((570, 1020), "id (PK), timestamp, actor, action, detail", font=f(12), fill=GREY)

d.text((40, 1048), "PK = primary key    FK = foreign key    (opt-in) = external lookup only when configured", font=f(13), fill=GREY)
im.save(OUT / "er_diagram.png")

# ---------------- 3. Integrity flow ----------------
W, H = 1400, 420
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 26), "Forensic Integrity Flow", font=f(30, True), fill=NAVY)
d.text((42, 68), "SHA-256 preservation and read-only baseline verification", font=f(16), fill=GREY)

steps = [
    ("1  UPLOAD", ["CSV / JSON file", "accepted via /upload"]),
    ("2  HASH", ["SHA-256 of file bytes", "computed once"]),
    ("3  UNIQUE NAME", ["UTC stamp + hash prefix", "no silent overwrite"]),
    ("4  STORE", ["original preserved in uploads/", "row in evidence + records"]),
    ("5  VERIFY", ["83-hash baseline manifest", "35/357/210/495 unchanged"]),
]
bw = 232
for i, (title, lines) in enumerate(steps):
    x = 40 + i * 268
    panel(d, (x, 160, x + bw, 320), title, lines, fill=WHITE if i % 2 else LIGHT, title_size=16, body_size=14)
    if i < 4:
        arrow_right(d, x + bw, x + 268, 240)
d.text((40, 370), "Additive schema only (CREATE TABLE IF NOT EXISTS)  |  real evidence DB/uploads opened read-only during documentation", font=f(15), fill=GREY)
im.save(OUT / "integrity_flow.png")

for p in sorted(OUT.glob("*.png")):
    print(p.name, p.stat().st_size, Image.open(p).size)
