"""Central path resolution with test isolation.

Env vars:
  FORENSICS_TEST_DB       -> if set, evidence DB path is replaced by this file
  FORENSICS_UPLOAD_DIR    -> if set, uploaded originals are stored here
Test runs MUST set both; production never sets them.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent  # core -> app -> project root
DB_ENV = "FORENSICS_TEST_DB"
UPLOAD_ENV = "FORENSICS_UPLOAD_DIR"


def evidence_db_path() -> Path:
    override = os.environ.get(DB_ENV, "").strip()
    return Path(override) if override else ROOT / "evidence.db"


def upload_dir() -> Path:
    override = os.environ.get(UPLOAD_ENV, "").strip()
    return Path(override) if override else ROOT / "uploads"


def is_test_mode() -> bool:
    return bool(os.environ.get(DB_ENV, "").strip() or os.environ.get(UPLOAD_ENV, "").strip())
