
from docx import Document
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
d=Document(ROOT/"docs/Project_Report.docx")
captions=[p.text for p in d.paragraphs if p.text.strip().startswith("Figure")]
print("figure captions:",len(captions))
for c in captions: print(" ",c[:100])
print("total images:",len(d.inline_shapes))
