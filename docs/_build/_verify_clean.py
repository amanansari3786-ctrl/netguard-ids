
from docx import Document
from pathlib import Path
d=Document(r"C:/Users/amana/Browser-History-Forensics-WORK/docs/Project_Report.docx")
caps=[p.text for p in d.paragraphs if p.text.strip().startswith("Figure")]
print("captions",len(caps),"images",len(d.inline_shapes))
for c in caps: print(" ",c[:80])
print("timeline present:",any("timeline" in c.lower() for c in caps))
