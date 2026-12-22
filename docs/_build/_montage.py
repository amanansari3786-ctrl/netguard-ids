
from pathlib import Path
from PIL import Image, ImageDraw
import pymupdf
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
PAGES = ROOT / "docs/_render/pages"
files = sorted(PAGES.glob("page_*.png"))
thumbs=[]
for f in files:
    im=Image.open(f).convert("RGB")
    im.thumbnail((300,420))
    thumbs.append((f.name,im))
cols=5; rows=(len(thumbs)+cols-1)//cols
sheet=Image.new("RGB",(cols*320,rows*450),(230,234,240))
d=ImageDraw.Draw(sheet)
for i,(name,im) in enumerate(thumbs):
    x=(i%cols)*320+10; y=(i//cols)*450+20
    sheet.paste(im,(x,y))
    d.text((x,y-16),name,fill=(20,20,30))
out=ROOT/"docs/_render/contact_sheet.png"
sheet.save(out)
print(out, sheet.size, len(thumbs))
