# -*- coding: utf-8 -*-
"""Render DOCX -> PDF via MS Word COM, then PDF -> per-page PNG via PyMuPDF."""
from pathlib import Path
import pythoncom, win32com.client
import pymupdf
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
DOCX = ROOT / "docs/Project_Report.docx"
PDF = ROOT / "docs/_render/Project_Report.pdf"
OUT = ROOT / "docs/_render/pages"
PDF.parent.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
pythoncom.CoInitialize()
word = win32com.client.Dispatch("Word.Application")
word.Visible = False
word.DisplayAlerts = 0
try:
    d = word.Documents.Open(str(DOCX), ReadOnly=True)
    d.Fields.Update()  # populate TOC/page field
    d.SaveAs(str(PDF), FileFormat=17)  # wdFormatPDF
    d.Close(False)
finally:
    word.Quit()
pdf = pymupdf.open(str(PDF))
print("PDF pages:", len(pdf))
for i, page in enumerate(pdf):
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1.3, 1.3))
    p = OUT / f"page_{i+1:02d}.png"
    pix.save(str(p))
    txt = page.get_text()
    print(f"page {i+1:02d}: {p.stat().st_size} bytes, {len(txt)} chars")
