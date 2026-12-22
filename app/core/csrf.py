"""Phase 8: lightweight CSRF token (session-bound, per-user)."""
from __future__ import annotations

import secrets


def ensure_token(session) -> str:
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(16)
        session["_csrf_token"] = token
    return token


def valid(session, submitted: str | None) -> bool:
    token = session.get("_csrf_token")
    return bool(token and submitted and secrets.compare_digest(token, submitted))
