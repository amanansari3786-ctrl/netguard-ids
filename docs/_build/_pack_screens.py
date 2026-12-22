
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
SC = ROOT / "docs/figures/screens"
OUT = ROOT / "docs/All_Screenshots.pdf"
SHEET = ROOT / "docs/All_Screenshots_ContactSheet.png"
shots = [
 ("fig_dashboard.png", "1. Investigation Dashboard - DB-backed statistics"),
 ("fig_browsers.png", "2. Browser & Profile Selection - read-only import"),
 ("fig_cases.png", "3. Investigation Cases - chain of custody"),
 ("fig_threats.png", "4. URL & Threat Intelligence - offline state"),
 ("fig_assistant.png", "5. AI Assistant - default OFF"),
 ("fig_reports.png", "6. Professional Forensic Reports"),
 ("fig_audit.png", "7. Security Audit Log"),
 ("fig_ipintel.png", "8. IP & Location Intelligence"),
 ("fig_team.png", "9. Investigators & Roles"),
]
NAVY = HexColor("#1F3564"); GREY = HexColor("#5A6473")
W, H = landscape(A4)
c = canvas.Canvas(str(OUT), pagesize=(W, H))
c.setTitle("Browser History Forensics - All Screenshots")
for i,(fn,cap) in enumerate(shots):
    im = Image.open(SC/fn).convert("RGB")
    iw,ih = im.size
    maxw, maxh = W-60, H-110
    s = min(maxw/iw, maxh/ih)
    w,h = iw*s, ih*s
    x,y = (W-w)/2, (H-h)/2 - 10
    c.setFillColor(NAVY); c.rect(0, H-46, W, 46, fill=1, stroke=0)
    c.setFillColor(HexColor("#FFFFFF")); c.setFont("Helvetica-Bold",16)
    c.drawString(24, H-30, "Browser History Forensics - UI Screenshots (isolated test database)")
    c.drawRightString(W-24, H-30, f"{i+1}/9")
    im.save(str(SC/"_tmp.png"))
    c.drawImage(str(SC/"_tmp.png"), x, y, width=w, height=h)
    c.setFillColor(NAVY); c.setFont("Helvetica-Bold",12)
    c.drawString(24, 34, cap)
    c.setFillColor(GREY); c.setFont("Helvetica",9)
    c.drawRightString(W-24, 34, "Dummy user: admin | no real URLs or secrets")
    c.showPage()
c.save()
(SC/"_tmp.png").unlink(missing_ok=True)
print("PDF:", OUT, OUT.stat().st_size, "bytes")

# Combined contact sheet PNG (3x3)
font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
tw, th = 620, 370
sheet = Image.new("RGB", (tw*3, (th+34)*3), (235,239,245))
d = ImageDraw.Draw(sheet)
for i,(fn,cap) in enumerate(shots):
    im = Image.open(SC/fn).convert("RGB")
    im.thumbnail((tw-16, th-16))
    x = (i%3)*tw + (tw-im.width)//2
    y = (i//3)*(th+34) + 30 + (th-im.height)//2
    sheet.paste(im,(x,y))
    d.text(((i%3)*tw+10, (i//3)*(th+34)+6), cap, font=font, fill=(31,53,100))
sheet.save(SHEET)
print("SHEET:", SHEET, SHEET.stat().st_size, "bytes", sheet.size)
