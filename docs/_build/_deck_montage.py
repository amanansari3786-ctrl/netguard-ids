from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
P = ROOT / "docs/_render/slides"
thumbs=[]
for f in sorted(P.glob("slide_*.png")):
    im=Image.open(f).convert("RGB"); im.thumbnail((400,230))
    thumbs.append((f.name,im))
cols=3; rows=(len(thumbs)+cols-1)//cols
sheet=Image.new("RGB",(cols*420,rows*260),(230,234,240))
d=ImageDraw.Draw(sheet)
for i,(name,im) in enumerate(thumbs):
    x=(i%cols)*420+10; y=(i//cols)*260+22
    sheet.paste(im,(x,y)); d.text((x,y-18),name,fill=(20,20,30))
out=ROOT/"docs/_render/deck_sheet.png"; sheet.save(out)
print(out, sheet.size, len(thumbs))
