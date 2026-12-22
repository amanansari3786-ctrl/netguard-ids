
import pymupdf
p=pymupdf.open(r"C:/Users/amana/Browser-History-Forensics-WORK/docs/_render/Project_Report.pdf")
for i,page in enumerate(p):
    t=page.get_text().strip().replace("\n"," ")
    print(f"P{i+1:02d}: {t[:220]}")
