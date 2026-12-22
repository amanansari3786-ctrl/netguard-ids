"""Embed the 8 captured screenshots into the project report DOCX."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DOC = ROOT / "Browser-History-Forensics-Project-Report.docx"
SKILL = Path("C:/Users/amana/AppData/Local/hermes/skills/productivity/docx/scripts")
PY = str(ROOT / ".venv/Scripts/python.exe")
SHOTS = ROOT / "report_screenshots"

# Build an edit spec: insert each image before a unique anchor paragraph.
spec = {"blocks": []}
items = [
    ("Detailed dashboard statistics and the Search & Filters panel.", "fig2_dashboard.png"),
    ("Browser & Profile Selection: six supported browsers with detection status.", "fig3_browsers.png"),
    ("Investigation cases list with case IDs and status.", "fig4_cases.png"),
    ("Threat Intelligence dashboard with offline scan results.", "fig5_threats.png"),
    ("AI Investigation Assistant answering from local evidence facts (offline).", "fig6_assistant_answer.png"),
    ("Professional forensic report download page.", "fig7_reports.png"),
    ("Security audit log with login and CSRF events.", "fig8_audit.png"),
]
# Use python-docx directly: append a "Screenshots" section with images+captions.
from docx import Document
from docx.shared import Mm, Pt

doc = Document(str(DOC))
doc.add_page_break()
doc.add_heading("APPENDIX — SCREENSHOTS", level=1)
for caption, fname in items:
    path = SHOTS / fname
    if not path.is_file():
        print("missing", fname)
        continue
    p = doc.add_paragraph()
    run = p.add_run()
    run.add_picture(str(path), width=Mm(160))
    cap = doc.add_paragraph()
    r = cap.add_run(caption)
    r.bold = True
    r.font.size = Pt(9)
    print("embedded", fname)
doc.save(str(DOC))
print("saved", DOC)
