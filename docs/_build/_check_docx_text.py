
from docx import Document
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
d=Document(ROOT/"docs/Project_Report.docx")
alltext="\n".join(p.text for p in d.paragraphs)+"\n"+"\n".join(c.text for t in d.tables for r in t.rows for c in r.cells)
for key in ["35","357","210","495","83","40/40","VIRUSTOTAL_API_KEY","not configured","100%","court","Aman Dhobi","Mangalayatan","single-user","2026","SHA-256"]:
    print(f"{key}: {alltext.lower().count(key.lower())}")
print("--- suspicious phrases ---")
for s in ["Aman Anand","Amity","2022","100% secure","court-admissible"]:
    print(s, s.lower() in alltext.lower())
