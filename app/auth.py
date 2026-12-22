"""Simple single-user authentication for the local forensics application.

Security design:
- Password hash (Werkzeug scrypt/pbkdf2) stored in auth.json next to this file.
- On first run the user sets a password at /setup (no default password exists).
- Alternatively FORENSICS_PASSWORD env var seeds the hash on first run.
- SECRET_KEY comes from FORENSICS_SECRET_KEY env var or a random per-process
  key (sessions invalidate on restart, which is safe for a local tool).
- No plaintext password or secret is stored in code or committed files.
"""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path

from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).resolve().parent.parent
AUTH_FILE = ROOT / "auth.json"  # gitignored — contains only a password HASH
ENV_USER = "FORENSICS_USERNAME"
ENV_PASS = "FORENSICS_PASSWORD"
ENV_SECRET = "FORENSICS_SECRET_KEY"


def get_secret_key() -> str:
    key = os.environ.get(ENV_SECRET, "").strip()
    return key if key else secrets.token_hex(32)


def _read() -> dict:
    try:
        data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def _write(data: dict) -> None:
    AUTH_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def is_configured() -> bool:
    return bool(_read().get("password_hash"))


def username() -> str:
    stored = _read().get("username")
    if stored:
        return stored
    return os.environ.get(ENV_USER, "admin").strip() or "admin"


def ensure_seeded() -> None:
    """Seed credentials from env on first run only; never overwrite existing."""
    if is_configured():
        return
    pw = os.environ.get(ENV_PASS, "").strip()
    if pw:
        _write({
            "username": username(),
            "password_hash": generate_password_hash(pw),
        })


def set_password(user: str, password: str) -> None:
    if not password:
        raise ValueError("Password must not be empty")
    _write({"username": user.strip() or "admin",
            "password_hash": generate_password_hash(password)})


def verify(user: str, password: str) -> bool:
    data = _read()
    stored_hash = data.get("password_hash")
    if not stored_hash:
        return False
    expected_user = data.get("username") or username()
    return user.strip() == expected_user and check_password_hash(stored_hash, password)
