"""Part A step 1: archive current evidence.db + 7 test upload files, verify SHA-256."""
import hashlib
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "uploads"
stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
ARCHIVE = ROOT.parent / f"PHASE1_TESTDATA_ARCHIVE-{stamp}"
ARCHIVE.mkdir()
print(f"ARCHIVE_DIR={ARCHIVE}")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


baseline = (ROOT / "PHASE1_BASELINE_MANIFEST.txt").read_text(encoding="utf-8").splitlines()
originals = {m.group(2) for line in baseline
             if (m := re.match(r"^([0-9A-F]{64})\s+\d+\s+(uploads/\S+)$", line))}

test_files = sorted(p for p in UPLOADS.glob("*")
                    if p.is_file() and p.relative_to(ROOT).as_posix() not in originals)
assert len(test_files) == 7, f"Expected 7 test files, found {len(test_files)}"

manifest = []
# Copy DB
src_db = ROOT / "evidence.db"
dst_db = ARCHIVE / "evidence.db"
shutil.copy2(src_db, dst_db)
src_hash, dst_hash = sha256_file(src_db), sha256_file(dst_db)
assert src_hash == dst_hash, "DB copy hash mismatch"
manifest.append(f"{dst_hash}  evidence.db (verified)")
print(f"DB archived + verified: {dst_hash[:24]}...")

# Copy (not move yet — move in step 3) the 7 test files
for p in test_files:
    dst = ARCHIVE / p.name
    shutil.copy2(p, dst)
    a, b = sha256_file(p), sha256_file(dst)
    assert a == b, f"hash mismatch: {p.name}"
    manifest.append(f"{a}  {p.name} (verified)")
    print(f"file archived + verified: {p.name}  {a[:20]}...")

(ARCHIVE / "SHA256SUMS.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
print(f"\nARCHIVE: {ARCHIVE}")
print(f"VERIFIED: {len(manifest)} items")
