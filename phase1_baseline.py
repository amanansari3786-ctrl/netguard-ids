"""Phase 1 baseline + verification: SHA-256 manifest of original evidence and
content checksums of all existing database rows. Read-only; never modifies data.

Usage: .venv/Scripts/python.exe phase1_baseline.py [output_file]
"""
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UPLOADS = ROOT / "uploads"
DBS = [
    (ROOT / "browser_history_store.db", ["urls", "visits"]),
    (ROOT / "evidence.db", ["evidence", "evidence_records"]),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def rows_checksum(conn: sqlite3.Connection, table: str) -> tuple:
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    # Deterministic order by primary key / rowid; canonical JSON per row.
    try:
        rows = conn.execute(f"SELECT * FROM {table} ORDER BY rowid").fetchall()
    except sqlite3.Error:
        rows = conn.execute(f"SELECT * FROM {table}").fetchall()
    canonical = [dict(zip(cols, [str(v) if v is not None else None for v in row])) for row in rows]
    blob = json.dumps(canonical, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return len(rows), hashlib.sha256(blob.encode("utf-8")).hexdigest().upper()


def main() -> None:
    out = []
    out.append("PHASE 1 BASELINE / VERIFICATION MANIFEST")
    out.append("Generated (UTC): " + datetime.now(timezone.utc).isoformat(timespec="seconds"))
    out.append("Project: " + str(ROOT))
    out.append("")
    out.append("=== ORIGINAL UPLOADED EVIDENCE (SHA-256) ===")
    files = sorted(p for p in UPLOADS.rglob("*") if p.is_file())
    for p in files:
        out.append(f"{sha256_file(p)}  {p.stat().st_size:>10}  {p.relative_to(ROOT).as_posix()}")
    out.append(f"TOTAL FILES: {len(files)}")
    out.append("")
    out.append("=== DATABASE ROW COUNTS + CONTENT CHECKSUMS ===")
    for db_path, tables in DBS:
        out.append(f"-- {db_path.name} (file sha256: {sha256_file(db_path)})")
        conn = sqlite3.connect(db_path)
        try:
            for table in tables:
                n, digest = rows_checksum(conn, table)
                out.append(f"{table}: rows={n} content_sha256={digest}")
        finally:
            conn.close()
    out.append("")
    text = "\n".join(out)
    print(text)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(text + "\n", encoding="utf-8")
        print(f"\nSaved: {sys.argv[1]}")


if __name__ == "__main__":
    main()
