# -*- coding: utf-8 -*-
"""Render-check: export DOCX/PPTX to PDF via local MS Office COM, rasterize with PyMuPDF.
Outputs ONLY docs/_render/*.png (temporary check artifacts). No source/DB/upload writes.
"""
from pathlib import Path
import win32com.client
import pymupdf

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
DOCS = ROOT / "docs"
OUT = DOCS / "_render"
OUT.mkdir(exist_ok=True)
word = win32com.client.DispatchEx("Word.Application")
word.Visible = False
ppt = win32com.client.DispatchEx("PowerPoint.Application")
try:
    d = word.Documents.Open(str(DOCS / "Project_Report.docx"), ReadOnly=True)
    d.SaveAs(str(OUT / "report.pdf"), FileFormat=17)
    d.Close(False)
    p = ppt.Presentations.Open(str(DOCS / "Project_Presentation.pptx"), WithWindow=False)
    p.SaveAs(str(OUT / "deck.pdf"), 32)
    p.Close()
finally:
    word.Quit(); ppt.Quit()

for name in ["report", "deck"]:
    doc = pymupdf.open(str(OUT / (name + ".pdf")))
    print(name, "pages/slides:", doc.page_count)
    for i in range(doc.page_count):
        pg = doc[i]
        pg.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2)).save(str(OUT / f"{name}_{i+1:02d}.png"))
    doc.close()
