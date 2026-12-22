# -*- coding: utf-8 -*-
"""Rebuild the old MS-Word project report with fresh real screenshots + live counts."""
import os, shutil, datetime
import docx
from docx.shared import Inches
from docx.oxml.ns import qn

ROOT = r"C:/Users/amana/Browser-History-Forensics-WORK"
OLD = os.path.join(ROOT, "..", "ALL_BACKUPS", "OLD_PPT_DOC_REMOVED_20261124", "Project_Report_Final.docx")
OUT = os.path.join(os.path.expanduser("~"), "Downloads", "Browser-History-Forensics-Project-Report-LIVE.docx")
SHOTS = os.path.join(ROOT, "docs", "figures", "screens_final")
BACKUP = os.path.join(ROOT, "ALL_BACKUPS")
os.makedirs(BACKUP, exist_ok=True)

stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
shutil.copy2(OLD, os.path.join(BACKUP, f"Project_Report_Final_pre-live_{stamp}.docx"))

d = docx.Document(OLD)

# find paragraphs that contain pictures, using Paragraph objects (not raw XML)
pic_paras = [p for p in d.paragraphs if len(p._p.xpath(".//w:drawing")) > 0]
print("picture paragraphs:", len(pic_paras))

files = [
    "fig_dashboard.png", "fig_browsers.png", "fig_cases.png", "fig_threats.png",
    "fig_reports.png", "fig_audit.png", "fig_ipintel.png", "fig_timeline.png",
]
captions = [
    "Figure 1 – Dashboard: live statistics, filters, activity timeline and records.",
    "Figure 2 – Browser & Profile Selection: six browsers with detection status.",
    "Figure 3 – Investigation Cases list with case IDs and status.",
    "Figure 4 – Threat Intelligence dashboard with offline scan results.",
    "Figure 5 – Professional forensic report download page (PDF / CSV / JSON).",
    "Figure 6 – Security Audit Log: local login and CSRF events.",
    "Figure 7 – IP Intelligence: evidence-derived IPs with anti-inference disclaimer.",
    "Figure 8 – Activity Timeline: chronological view of analysed records.",
]

n = min(len(pic_paras), len(files))
for p, f, cap in zip(pic_paras[:n], files[:n], captions[:n]):
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    p.add_run().add_picture(os.path.join(SHOTS, f), width=Inches(6.0))
    p.add_run(" " + cap)
print("replaced images:", n, "of", len(pic_paras))

# broken placeholder
for p in d.paragraphs:
    if p.text.strip().startswith("[INSERT SCREENSHOT"):
        p.text = "Figure 8 – Export Records: CSV / PDF / JSON export of analysed records."

# live counts in the results intro
for p in d.paragraphs:
    if p.text.startswith("The application was tested with a sample dataset"):
        p.text = (
            "The application was tested against the live evidence store and an isolated test database. "
            "Current live counts: 212 evidence items, 496 evidence records, 90 audit-log events, 20 threat findings "
            "and 85 preserved upload files. The protected baseline remains intact at 35 unique URLs, 357 visits, "
            "210 evidence items, 495 evidence records and 83 original upload hashes. The live Firefox profile "
            "(MSIX path) exposes 3,029 places / 4,642 visits in read-only mode, and all UI counters are derived "
            "from the stored records. VirusTotal, IP geolocation and AI provider calls were not exercised with "
            "real keys; their graceful 'not configured' path was verified instead."
        )

# private browsing limitation before Conclusion
target = None
for p in d.paragraphs:
    if p.style.name.startswith("Heading") and p.text.strip().upper().startswith("9. CONCLUSION"):
        target = p
        break
if target is not None:
    newp = target.insert_paragraph_before(
        "Limitation – private / incognito browsing is not captured. The application reads only the history "
        "that the browser recorded in its local databases (Chrome/Edge/Brave History, Firefox places.sqlite). "
        "A private or incognito window writes no entry to those files, so such searches are invisible to this "
        "tool and are not reported as 'not found'. Deleted history and other devices are likewise outside scope. "
        "Incognito-mode detection is therefore listed under Future Work as a proposal, not a built feature."
    )
    newp.style = d.styles["Normal"]

cp = d.core_properties
cp.title = "Browser History Forensics – Project Report (live rebuild)"
cp.author = "Aman Dhobi"
cp.last_modified_by = "Aman Dhobi"
cp.comments = "Rebuilt from the original MS-Word template with fresh real screenshots and live evidence counts."

d.save(OUT)
print("saved:", OUT, os.path.getsize(OUT))
