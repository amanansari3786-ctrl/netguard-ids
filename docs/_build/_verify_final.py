
from docx import Document
from pptx import Presentation
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
d=Document(ROOT/"docs/Project_Report.docx")
texts=[p.text for p in d.paragraphs if p.text.strip()]
print("DOCX paras:",len(d.paragraphs),"tables:",len(d.tables),"images:",len(d.inline_shapes))
print("First:",texts[:4])
print("Has Aman Dhobi:", any("Aman Dhobi" in t for t in texts))
print("Has 25-page markers:", [t for t in texts if t.startswith("15.") or t.startswith("16.") or "Appendix A" in t][:5])
p=Presentation(ROOT/"docs/Project_Presentation.pptx")
print("PPT slides:",len(p.slides._sldIdLst))
slide_texts=[" | ".join(sh.text for sh in s.shapes if sh.has_text_frame)[:120] for s in p.slides]
for i,t in enumerate(slide_texts,1): print(f"  {i}: {t}")
