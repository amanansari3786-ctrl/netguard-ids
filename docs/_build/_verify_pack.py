
import pymupdf
from pathlib import Path
p=pymupdf.open(r"C:/Users/amana/Browser-History-Forensics-WORK/docs/All_Screenshots.pdf")
print("PDF pages:",len(p))
for i,pg in enumerate(p,1):
    t=pg.get_text()
    print(f" page {i}: {len(t)} chars | {t.splitlines()[1][:55] if len(t.splitlines())>1 else ''}")
