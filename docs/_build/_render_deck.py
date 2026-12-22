# -*- coding: utf-8 -*-
"""Render PPTX -> PDF via MS PowerPoint COM -> per-slide PNG via PyMuPDF."""
from pathlib import Path
import pythoncom, win32com.client, pymupdf
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
PPTX = ROOT / "docs/Project_Presentation.pptx"
PDF = ROOT / "docs/_render/Project_Presentation.pdf"
OUT = ROOT / "docs/_render/slides"
PDF.parent.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
pythoncom.CoInitialize()
pp = win32com.client.Dispatch("PowerPoint.Application")
pp.Visible = True  # PowerPoint cannot be hidden
try:
    pres = pp.Presentations.Open(str(PPTX), WithWindow=False)
    pres.SaveAs(str(PDF), 32)  # ppSaveAsPDF
    pres.Close()
finally:
    pp.Quit()
pdf = pymupdf.open(str(PDF))
print("Slides rendered:", len(pdf))
for i, page in enumerate(pdf):
    pix = page.get_pixmap(matrix=pymupdf.Matrix(1.2, 1.2))
    p = OUT / f"slide_{i+1:02d}.png"
    pix.save(str(p))
    txt = page.get_text().strip()
    print(f"slide {i+1:02d}: {p.stat().st_size} bytes, {len(txt)} chars")
