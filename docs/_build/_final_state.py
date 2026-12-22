
from pathlib import Path
from docx import Document
from pptx import Presentation
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK"); D=ROOT/"docs"
r=Document(D/"Project_Report.docx"); p=Presentation(D/"Project_Presentation.pptx")
imgs=sum(1 for s in p.slides for sh in s.shapes if sh.shape_type==13)
print("REPORT:", (D/"Project_Report.docx").stat().st_size,"bytes | images",len(r.inline_shapes),"| tables",len(r.tables))
print("DECK:",(D/"Project_Presentation.pptx").stat().st_size,"bytes | slides",len(p.slides._sldIdLst),"| images",imgs)
for f in ["figures/architecture.png","figures/er_diagram.png","figures/integrity_flow.png","BASELINE_COMPARE_AFTER_DOCS.md","BASELINE_COMPARE_AFTER_DOCS.txt"]:
    print("OK" if (D/f).exists() else "MISSING",f)
