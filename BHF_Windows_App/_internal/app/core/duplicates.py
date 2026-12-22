"""Deterministic duplicate detection for browser history records.

Key = SHA-256 of canonical (url | timestamp | browser) — no records are
deleted or merged; duplicates are only flagged/reported.
"""
from __future__ import annotations

import hashlib
from collections import Counter
from typing import Any


def fingerprint(url: str, timestamp: str, browser: str) -> str:
    payload = f"{(url or '').strip().lower()}|{(timestamp or '').strip()}|{(browser or '').strip().lower()}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()


def detect(records: list[dict[str, Any]]) -> dict[str, Any]:
    keys = []
    for r in records:
        keys.append(fingerprint(
            str(r.get("url", "")), str(r.get("timestamp", "")),
            str(r.get("source_browser", r.get("browser", ""))),
        ))
    counts = Counter(keys)
    dup_keys = {k: n for k, n in counts.items() if n > 1}
    dup_indices = []
    seen: set[str] = set()
    for i, k in enumerate(keys):
        if k in dup_keys:
            if k in seen:
                dup_indices.append(i)
            else:
                seen.add(k)
    return {
        "total": len(records),
        "unique": len(counts),
        "duplicate_groups": len(dup_keys),
        "duplicate_records": len(dup_indices),
        "duplicate_indices": dup_indices,
        "duplicate_keys": dup_keys,
    }
