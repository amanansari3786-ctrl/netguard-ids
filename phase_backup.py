"""Phase backup: copy both DBs + uploads/ into a timestamped folder and write manifest."""
import hashlib
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
phase = __import__("sys").argv[1] if len(__import__("sys").argv) > 1 else "phase"
stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
dest = ROOT.parent / f"BACKUP_{phase.upper()}_{stamp}"
dest.mkdir()
lines = []
for name in ("browser_history_store.db", "evidence.db"):
    src = ROOT / name
    shutil.copy2(src, dest / name)
    digest = hashlib.sha256(src.read_bytes()).hexdigest().upper()
    lines.append(f"{digest}  {name}")
    print(f"backed up {name} sha256={digest[:16]}...")
files = sorted(p for p in (ROOT / "uploads").glob("*") if p.is_file())
for p in files:
    digest = hashlib.sha256(p.read_bytes()).hexdigest().upper()
    lines.append(f"{digest}  uploads/{p.name}")
(dest / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"BACKUP: {dest}")
print(f"uploads: {len(files)} files")
