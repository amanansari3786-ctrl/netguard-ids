"""Phase 4: IP & location intelligence — evidence-derived only.

Rules:
- Extract IPv4/IPv6 literals that literally appear in the evidence records.
- Never invent an IP and never claim a visitor's public IP or exact location.
- Country/ASN lookup is OPT-IN via ip-api.com (free, no key) and only when the
  user clicks; otherwise a clear "not looked up" state is shown.
- Additive table only.
"""
from __future__ import annotations

import ipaddress
import json
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from app.core.paths import evidence_db_path

SCHEMA = """
CREATE TABLE IF NOT EXISTS ip_findings (
    ip          TEXT PRIMARY KEY,
    source      TEXT NOT NULL DEFAULT 'evidence_text',
    country     TEXT NOT NULL DEFAULT '',
    asn         TEXT NOT NULL DEFAULT '',
    isp         TEXT NOT NULL DEFAULT '',
    note        TEXT NOT NULL DEFAULT '',
    checked_at  TEXT NOT NULL
);
"""

IPV4 = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
IPV6 = re.compile(r"\b(?:[0-9A-Fa-f]{0,4}:){3,7}[0-9A-Fa-f]{0,4}\b")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def extract_from_evidence(limit: int = 10000) -> list[str]:
    """Find IP literals in stored URLs/titles — no fabrication."""
    conn = sqlite3.connect(str(evidence_db_path()))
    found: set[str] = set()
    try:
        rows = conn.execute(
            "SELECT url, title FROM evidence_records LIMIT ?", (limit,)
        ).fetchall()
        for url, title in rows:
            for text in (url or "", title or ""):
                for m in IPV4.findall(text) + IPV6.findall(text):
                    try:
                        ip = ipaddress.ip_address(m.strip(".,"))
                        # ignore private/link-local/loopback — not useful as evidence indicators
                        if ip.is_global:
                            found.add(str(ip))
                    except ValueError:
                        pass
    finally:
        conn.close()
    return sorted(found)


def record_ips(ips: list[str]) -> int:
    with _connect() as conn:
        for ip in ips:
            conn.execute(
                "INSERT OR IGNORE INTO ip_findings (ip,source,note,checked_at) VALUES (?,?,?,?)",
                (ip, "evidence_text",
                 "Extracted literally from evidence. Not the visitor's IP. No lookup performed.",
                 _now()),
            )
    return len(ips)


def lookup(ip: str) -> dict[str, Any]:
    """Explicit opt-in only. Sends the IP to ip-api.com; no evidence content."""
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        return {"status": "invalid", "message": "Not a valid IP literal."}
    url = f"http://ip-api.com/json/{urllib.parse.quote(ip)}?fields=status,country,query"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "forensics-platform/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("status") != "success":
            return {"status": "error", "message": "Lookup service returned no data."}
        country = data.get("country", "")
        with _connect() as conn:
            conn.execute(
                "UPDATE ip_findings SET country=?, note=?, checked_at=? WHERE ip=?",
                (country,
                 "Country from external ip-api.com lookup. ASN/ISP not queried. "
                 "This is NOT the visitor's location; it is the geolocation of an IP found in evidence.",
                 _now(), ip),
            )
        return {"status": "ok", "ip": ip, "country": country}
    except Exception as e:
        return {"status": "error", "message": f"Lookup unavailable: {type(e).__name__}"}


def findings() -> list[dict[str, Any]]:
    with _connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM ip_findings ORDER BY ip").fetchall()]
