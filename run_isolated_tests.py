"""Isolated test runner: ALL writes go to testdata/, never to real DB/uploads.

Usage: .venv/Scripts/python.exe run_isolated_tests.py [ui|api]
Env: FORENSICS_TEST_DB, FORENSICS_UPLOAD_DIR, FORENSICS_SECRET_KEY are set here.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TDIR = ROOT / "testdata"
TDIR.mkdir(exist_ok=True)
(TDIR / "uploads").mkdir(exist_ok=True)
env = os.environ.copy()
env["FORENSICS_TEST_DB"] = str(TDIR / "test_evidence.db")
env["FORENSICS_UPLOAD_DIR"] = str(TDIR / "uploads")
env["FORENSICS_SECRET_KEY"] = "isolated_test_key_phase1"

# Reset test DB from pristine baseline every run — NEVER touches real evidence.db
import shutil
baseline = ROOT.parent / "PHASE1_PRECORE_BACKUP-20261119_194847" / "evidence.db"
if baseline.is_file():
    shutil.copy2(baseline, env["FORENSICS_TEST_DB"])
    print("test DB reset from baseline backup")
else:
    print("WARNING: baseline backup not found; reusing existing test DB")

mode = sys.argv[1] if len(sys.argv) > 1 else "api"
if mode == "ui":
    cmd = [str(ROOT / ".venv" / "Scripts" / "python.exe"), str(ROOT / "phase1_ui_tests.py")]
else:
    cmd = [str(ROOT / ".venv" / "Scripts" / "python.exe"), str(ROOT / "phase1_isolated_tests.py")]
print("Running:", " ".join(cmd))
sys.exit(subprocess.run(cmd, env=env, cwd=str(ROOT)).returncode)
