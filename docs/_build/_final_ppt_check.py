
from pptx import Presentation
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
p=Presentation(ROOT/"docs/Project_Presentation.pptx")
print("slides:",len(p.slides._sldIdLst))
imgs=0
for i,s in enumerate(p.slides,1):
    n=sum(1 for sh in s.shapes if sh.shape_type==13)
    imgs+=n
    title=next((sh.text for sh in s.shapes if sh.has_text_frame and sh.text.strip()), "")[:50]
    print(f"  {i:02d}: imgs={n} | {title}")
print("total images:",imgs)
alltext=" ".join(sh.text for s in p.slides for sh in s.shapes if sh.has_text_frame)
for k in ["40/40","23/23","29/29","83","35","357","210","495","VIRUSTOTAL","single-user","100% secure","court"]:
    print(k, k.lower() in alltext.lower())
