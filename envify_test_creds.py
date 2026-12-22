"""One-off: make test scripts read credentials from env (GitHub-safe)."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent
files = [p for p in root.glob("*.py") if "TestPass123" in p.read_text(errors="ignore")]
for p in files:
    if p.name in {"test_creds_helper.py", __file__.split("\\")[-1]}:
        continue
    s = p.read_text(encoding="utf-8", errors="ignore")
    if "import os" not in s.split("\n")[:40]:
        lines = s.splitlines(keepends=True)
        # insert after last top-level import block start
        idx = next((i for i, l in enumerate(lines) if l.startswith("import ") or l.startswith("from ")), 0)
        lines.insert(idx, "import os\n")
        s = "".join(lines)
    s = s.replace('"TestPass123"', 'os.environ.get("FORENSICS_PASSWORD", "TestPass123")')
    s = s.replace("'TestPass123'", 'os.environ.get("FORENSICS_PASSWORD", "TestPass123")')
    # restore literal inside "no password leaked" assertions (nothing to env-ify there)
    s = s.replace('os.environ.get("FORENSICS_PASSWORD", "TestPass123") not in body', '"TestPass123" not in body')
    s = s.replace('os.environ.get("FORENSICS_PASSWORD", "TestPass123") not in pg.inner_text("body")', '"TestPass123" not in pg.inner_text("body")')
    s = s.replace('"admin"', 'os.environ.get("FORENSICS_USERNAME", "admin")')
    s = s.replace("'admin'", 'os.environ.get("FORENSICS_USERNAME", "admin")')
    p.write_text(s, encoding="utf-8")
    print("env-ified", p.name)
