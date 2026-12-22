"""Part A steps 2-4: restore baseline DB, move test files into archive,
fix analysis_sessions ROOT path, create table in root DB, archive app/evidence.db."""
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_DB = ROOT.parent / "PHASE1_PRECORE_BACKUP-20261119_194847" / "evidence.db"
ARCHIVE = sorted(ROOT.parent.glob("PHASE1_TESTDATA_ARCHIVE-*"), key=lambda p: p.stat().st_mtime)[-1]
assert BASE_DB.is_file(), f"Baseline DB missing: {BASE_DB}"

# --- Step 2: restore root evidence.db from baseline (browser_history_store.db untouched) ---
cur_hash_before = __import__("hashlib").sha256((ROOT / "evidence.db").read_bytes()).hexdigest().upper()
shutil.copy2(BASE_DB, ROOT / "evidence.db")
import sqlite3
conn = sqlite3.connect(ROOT / "evidence.db")
counts = (conn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0],
          conn.execute("SELECT COUNT(*) FROM evidence_records").fetchone()[0])
print(f"Step2: restored evidence.db -> evidence={counts[0]}, records={counts[1]} (was {cur_hash_before[:12]}...)")
assert counts == (210, 495), f"Restore failed: {counts}"
conn.close()

# --- Step 3: MOVE the 7 test files from uploads/ into archive ---
baseline = (ROOT / "PHASE1_BASELINE_MANIFEST.txt").read_text(encoding="utf-8").splitlines()
originals = {m.group(2) for line in baseline
             if (m := re.match(r"^([0-9A-F]{64})\s+\d+\s+(uploads/\S+)$", line))}
moved = []
for p in sorted((ROOT / "uploads").glob("*")):
    if p.is_file() and p.relative_to(ROOT).as_posix() not in originals:
        dest = ARCHIVE / f"moved_{p.name}"
        assert not dest.exists(), f"archive conflict: {dest}"
        shutil.move(str(p), str(dest))
        moved.append(p.name)
assert len(moved) == 7, f"Expected to move 7, moved {len(moved)}"
print(f"Step3: moved {len(moved)} test files into {ARCHIVE.name}")

# --- Step 4a: fix analysis_sessions ROOT bug (app/core -> project root) ---
mod = ROOT / "app" / "core" / "analysis_sessions.py"
text = mod.read_text(encoding="utf-8")
old = 'ROOT = Path(__file__).resolve().parent.parent\nDB_PATH = ROOT / "evidence.db"'
new = 'ROOT = Path(__file__).resolve().parent.parent.parent  # app/core -> project root\nDB_PATH = ROOT / "evidence.db"'
assert old in text, "analysis_sessions ROOT line not found"
mod.write_text(text.replace(old, new), encoding="utf-8")
print("Step4a: analysis_sessions.py ROOT fixed to project root")

# --- Step 4b: create table in ROOT evidence.db (additive) ---
import importlib
import sys
sys.path.insert(0, str(ROOT))
import app.core.analysis_sessions as sessions
importlib.reload(sessions)
assert sessions.DB_PATH == ROOT / "evidence.db", f"wrong DB path: {sessions.DB_PATH}"
conn = sqlite3.connect(ROOT / "evidence.db")
conn.executescript(sessions.SCHEMA)
conn.commit()
tables = [r[0] for r in conn.execute("select name from sqlite_master where type='table'")]
conn.close()
assert "analysis_sessions" in tables
print(f"Step4b: analysis_sessions created in ROOT evidence.db; tables={tables}")

# --- Step 4c: archive stray app/evidence.db (move, never delete) ---
stray = ROOT / "app" / "evidence.db"
if stray.exists():
    shutil.move(str(stray), str(ARCHIVE / "app_evidence.db.stray"))
    print("Step4c: app/evidence.db moved into archive")

# --- Step 4d: final quick verify (no baseline compare yet — step 6 does full) ---
print(f"\nARCHIVE used: {ARCHIVE}")
print("Files now in uploads/:", len(list((ROOT / 'uploads').glob('*'))))
