# Restore production evidence DB to the verified baseline after an accidental test upload.
# Moves (never deletes) the one extra upload file into its backup folder.
import sqlite3, shutil
from pathlib import Path

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
EID = "52a90db6289d439abeec28dacd47f2b8"
TOKEN = "670e7a85f7d1470382e567ef17945fac"
F = ROOT / "uploads" / "20261125_165240_869951_5FDF1E0B399B_sample_chrome.json"
ARC = ROOT / "ALL_BACKUPS" / "prod_accidental_upload_restore_20261125_223155"

if F.exists():
    shutil.move(str(F), str(ARC / F.name))
    print("archived", F.name)
c = sqlite3.connect(ROOT / "evidence.db")
print("before", c.execute("select count(*) from evidence").fetchone()[0])
c.execute("delete from evidence_records where evidence_id=?", (EID,))
c.execute("delete from custody_log where evidence_id=?", (EID,))
c.execute("delete from evidence where id=?", (EID,))
c.execute("delete from analysis_sessions where token=?", (TOKEN,))
c.commit()
for db, tables in [("browser_history_store.db", ["urls", "visits"]),
                   ("evidence.db", ["evidence", "evidence_records", "analysis_sessions"])]:
    cc = sqlite3.connect(ROOT / db)
    print(db, {t: cc.execute(f"select count(*) from {t}").fetchone()[0] for t in tables})
print("uploads files", len([p for p in (ROOT / "uploads").iterdir() if p.is_file()]))
