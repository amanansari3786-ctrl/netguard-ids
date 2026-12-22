# -*- coding: utf-8 -*-
"""Rebuild ER diagram cleanly: 3-column grid, no cut-off, no crossing connectors."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
OUT = ROOT / "docs/figures"
FONT = "C:/Windows/Fonts/arial.ttf"
FONT_B = "C:/Windows/Fonts/arialbd.ttf"
NAVY, TEAL, PALE = (31, 53, 100), (0, 140, 166), (247, 250, 253)
GREY, BORDER, WHITE = (90, 100, 115), (180, 196, 216), (255, 255, 255)
f = lambda s, b=False: ImageFont.truetype(FONT_B if b else FONT, s)

W, H = 1400, 1140
im = Image.new("RGB", (W, H), PALE)
d = ImageDraw.Draw(im)
d.rectangle((0, 0, W, 8), fill=TEAL)
d.text((40, 26), "Database Design - Entity Relationship Diagram", font=f(30, True), fill=NAVY)
d.text((42, 68), "14 tables total: evidence.db (12) + browser_history_store.db (2) - from sqlite_master", font=f(16), fill=GREY)

def entity(box, name, cols):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=8, fill=WHITE, outline=BORDER, width=2)
    d.rectangle((x0, y0, x1, y0 + 30), fill=NAVY)
    d.text((x0 + 10, y0 + 5), name, font=f(15, True), fill=WHITE)
    y = y0 + 38
    for c in cols:
        d.text((x0 + 12, y), c, font=f(13), fill=NAVY if "(PK)" in c else GREY)
        y += 21

C1, C2, C3 = (60, 430), (545, 935), (1045, 1340)
rows = [130, 310, 490, 670, 850]

col1 = [
    ("urls  [browser_history_store.db]", ["url_id (PK)", "url, title, domain", "visit_count"]),
    ("visits  [browser_history_store.db]", ["visit_id (PK)", "url_id (FK -> urls)", "timestamp, browser"]),
    ("analysis_sessions", ["token (PK)", "records_json, source_json", "created_at"]),
    ("threat_findings", ["id (PK)", "indicator (unique)", "kind, verdict", "created_at"]),
    ("investigators", ["id (PK), username", "role, created_at"]),
]
col2 = [
    ("evidence  [evidence.db]", ["id (PK)", "source_type, browser_name", "original_name, file_path", "sha256, import_timestamp"]),
    ("evidence_records", ["id (PK)", "evidence_id (FK -> evidence)", "url, domain, timestamp", "record_hash"]),
    ("ip_findings", ["id (PK)", "ip_literal", "evidence_id (FK)", "country (opt-in), created_at"]),
    ("ai_interactions", ["id (PK)", "question, facts_digest", "response, status", "created_at"]),
    ("audit_log", ["id (PK)", "timestamp, actor", "action, detail"]),
]
col3 = [
    ("cases", ["case_id (PK)", "title, status", "investigator, notes"]),
    ("case_evidence", ["case_id (FK -> cases)", "evidence_id (FK -> evidence)", "linked_at"]),
    ("custody_log", ["id (PK)", "evidence_id (FK)", "case_id (FK), action", "actor, timestamp"]),
    ("case_notes", ["id (PK)", "case_id (FK)", "note, author", "created_at"]),
]

for (name, cols), y in zip(col1, rows):
    entity((C1[0], y, C1[1], y + 145), name, cols)
for (name, cols), y in zip(col2, rows):
    entity((C2[0], y, C2[1], y + 145), name, cols)
for (name, cols), y in zip(col3, rows[:4]):
    entity((C3[0], y, C3[1], y + 145), name, cols)

# Non-crossing connectors only (vertical in-column + one same-row horizontal)
def vconn(x, y1, y2):
    d.line((x, y1, x, y2), fill=TEAL, width=3)
def hconn(x1, x2, y):
    d.line((x1, y, x2, y), fill=TEAL, width=3)

vconn((C1[0] + C1[1]) // 2, rows[0] + 145, rows[1])          # urls -> visits
vconn((C2[0] + C2[1]) // 2, rows[0] + 145, rows[1])          # evidence -> evidence_records
vconn((C3[0] + C3[1]) // 2, rows[0] + 145, rows[1])          # cases -> case_evidence
hconn(C2[1], C3[0], rows[1] + 72)                            # evidence_records -> case_evidence

d.text((40, 1090), "PK = primary key    FK = foreign key    (opt-in) = external lookup only when configured", font=f(14), fill=GREY)
out = OUT / "er_diagram.png"
im.save(out)
print(out.name, out.stat().st_size, Image.open(out).size)
