
import os, sqlite3
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
db=ROOT/"testdata/test_evidence.db"
c=sqlite3.connect(str(db))
for t in ["evidence","evidence_records","cases","audit_log"]:
    try: print(t, c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    except Exception as e: print(t,"ERR",e)
c.close()
print("auth.json exists:", (ROOT/"auth.json").exists())
