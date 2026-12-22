
from pathlib import Path
import re
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
def parse(p):
    lines=Path(p).read_text(encoding="utf-8").splitlines()
    hashes={}; rows={}
    for ln in lines:
        m=re.match(r"^([0-9A-F]{64})\s+\d+\s+(uploads/\S+)$", ln)
        if m: hashes[m.group(2)]=m.group(1)
        m=re.match(r"^(\w+): rows=(\d+) content_sha256=([0-9A-F]+)$", ln)
        if m: rows[m.group(1)]=(int(m.group(2)),m.group(3))
    return hashes,rows
o,orr=parse(ROOT/"PHASE1_BASELINE_MANIFEST.txt")
n,nrr=parse(ROOT/"docs/BASELINE_COMPARE_AFTER_DOCS.txt")
print("Original upload hashes:",len(o)," New:",len(n))
print("Hash set identical:", o==n)
if o!=n:
    print("missing:",set(o)-set(n)); print("extra:",set(n)-set(o)); print("changed:",[k for k in o if k in n and o[k]!=n[k]])
print("Rows original:",orr)
print("Rows new:     ",nrr)
print("Rows identical:", orr==nrr)
