"""Remove ONLY the 2 evidence rows created by the 5001 browser-upload tests,
after archiving the DB and the two generated upload files (no deletion of originals)."""
import sqlite3, shutil, json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = ROOT / "evidence.db"
TARGETS = {"27ab0122420b4611919f54d528961405", "6ab56b59c66f4fc0a02c75ff1b1cd067"}
arc = ROOT / f"UPLOAD_TEST_ARCHIVE-{datetime.now().strftime('%Y%m%d_%H%M%S')}"
arc.mkdir()
shutil.copy2(DB, arc / "evidence_before.db")
conn = sqlite3.connect(DB); conn.row_factory = sqlite3.Row
rows = [dict(r) for r in conn.execute("SELECT * FROM evidence")]
target_rows = [r for r in rows if r["id"] in TARGETS]
if len(target_rows) != 2:
    raise SystemExit(f"STOP: expected exactly 2 target rows, got {len(target_rows)}")
(arc / "removed_rows.json").write_text(json.dumps(target_rows, default=str, indent=2))
for r in target_rows:
    p = Path(r["file_path"] or "")
    if p.is_file() and "uploads" in str(p):
        shutil.move(str(p), str(arc / p.name))
        print("archived file:", p.name)
conn.execute("DELETE FROM evidence_records WHERE evidence_id IN (?,?)", tuple(TARGETS))
conn.execute("DELETE FROM evidence WHERE id IN (?,?)", tuple(TARGETS))
conn.commit()
print("evidence:", conn.execute("select count(*) from evidence").fetchone()[0],
      "records:", conn.execute("select count(*) from evidence_records").fetchone()[0])
conn.close()
print("archive:", arc)
