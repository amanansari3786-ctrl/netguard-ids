# -*- coding: utf-8 -*-
"""Read-only fresh counts: Flask url_map + sqlite_master. Uses isolated test DB for app init."""
import os, sqlite3, json
from pathlib import Path
ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
os.chdir(str(ROOT))
os.environ["FORENSICS_TEST_DB"] = str(ROOT / "testdata/test_evidence.db")
os.environ["FORENSICS_UPLOAD_DIR"] = str(ROOT / "testdata/uploads")
os.environ["FORENSICS_SECRET_KEY"] = "docs_verification_only"
import sys; sys.path.insert(0, str(ROOT))
from app import create_app
app = create_app()
rules = sorted({(r.rule, ",".join(sorted(m for m in r.methods if m not in ("HEAD","OPTIONS")))) for r in app.url_map.iter_rules()})
print("ROUTE_RULES total:", len(rules))
for r in rules: print("  ", r[0], "|", r[1])

def master(db):
    uri = "file:" + str(db).replace("\\", "/") + "?mode=ro"
    c = sqlite3.connect(uri, uri=True)
    rows = c.execute("SELECT name,type FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
    c.close()
    return rows
for name in ["evidence.db", "browser_history_store.db", "testdata/test_evidence.db"]:
    t = master(ROOT / name)
    print("\nSQLITE_MASTER", name, "tables:", len(t))
    print("  ", [x[0] for x in t])
