"""Phase 3: URL & threat intelligence.

Rules:
- Local heuristics run offline, no network, no URL visiting.
- VirusTotal is OPT-IN only via env VIRUSTOTAL_API_KEY; only hashed/hostname
  indicators are sent. No evidence files and no browsing URLs are uploaded
  unless the user explicitly clicks "Check reputation".
- Results stored in an additive table; API key never stored in DB or shown in UI.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from app.core.paths import evidence_db_path

VT_ENV = "VIRUSTOTAL_API_KEY"
SCHEMA = """
CREATE TABLE IF NOT EXISTS threat_findings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    indicator   TEXT NOT NULL,
    kind        TEXT NOT NULL,
    source      TEXT NOT NULL,
    risk_score  INTEGER NOT NULL DEFAULT 0,
    verdict     TEXT NOT NULL DEFAULT '',
    reasons_json TEXT NOT NULL DEFAULT '[]',
    checked_at  TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS idx_threat_indicator
    ON threat_findings(indicator, source);
"""

# local heuristics — indicators are patterns, never visited
SUSPICIOUS_HOST = re.compile(
    r"(?:^|\.)(?:xyz|top|click|link|download|tk|ml|ga|cf|gq|work|su)$", re.I
)
PHISH_WORDS = re.compile(
    r"(login|verify|account|secure|update|password|signin|banking|paypal|webmail)", re.I
)
IP_LITERAL = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def host_of(url: str) -> str:
    try:
        return urllib.parse.urlparse(url).hostname or ""
    except Exception:
        return ""


def _store(indicator: str, kind: str, source: str, score: int,
           verdict: str, reasons: list[str]) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO threat_findings (indicator,kind,source,risk_score,verdict,reasons_json,checked_at) "
            "VALUES (?,?,?,?,?,?,?) ON CONFLICT(indicator,source) DO UPDATE SET "
            "risk_score=excluded.risk_score, verdict=excluded.verdict, "
            "reasons_json=excluded.reasons_json, checked_at=excluded.checked_at",
            (indicator, kind, source, score, verdict,
             json.dumps(reasons), _now()),
        )


def analyze_local(url: str) -> dict[str, Any]:
    """Offline analysis of a URL string. Never opens a network connection."""
    host = host_of(url)
    reasons: list[str] = []
    score = 0
    if not host:
        reasons.append("No parseable host in URL")
    else:
        if IP_LITERAL.match(host):
            score += 25
            reasons.append("Host is a bare IP literal (common in phishing)")
        if SUSPICIOUS_HOST.search(host):
            score += 20
            reasons.append("Domain uses a commonly abused TLD/keyword")
        if PHISH_WORDS.search(host):
            score += 15
            reasons.append("Host contains authentication/financial keywords")
        if urllib.parse.urlparse(url).scheme not in ("http", "https"):
            score += 10
            reasons.append("Non-standard URL scheme")
        if len(host.split(".")) > 4:
            score += 10
            reasons.append("Excessive subdomain depth")
    verdict = "suspicious" if score >= 25 else ("low" if score else "clean")
    result = {
        "indicator": host or url[:200], "kind": "domain", "source": "local_heuristic",
        "risk_score": score, "verdict": verdict, "reasons": reasons,
        "note": "Heuristic observation only — not proof of malicious intent.",
    }
    _store(result["indicator"], "domain", "local_heuristic", score, verdict, reasons)
    return result


def vt_configured() -> bool:
    return bool(os.environ.get(VT_ENV, "").strip())


def check_virustotal(indicator: str) -> dict[str, Any]:
    """Explicit opt-in reputation check. Sends ONLY the host/IP indicator."""
    key = os.environ.get(VT_ENV, "").strip()
    if not key:
        return {"configured": False, "status": "not_configured",
                "message": f"Set {VT_ENV} to enable. No data was sent."}
    indicator = indicator.strip()
    if not re.fullmatch(r"[A-Za-z0-9.\-:]+", indicator):
        return {"configured": True, "status": "invalid_indicator",
                "message": "Only domains / IPs are accepted; no URLs or files sent."}
    endpoint = "https://www.virustotal.com/api/v3/domains/" + urllib.parse.quote(indicator)
    try:
        req = urllib.request.Request(endpoint, headers={"x-apikey": key})
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        stats = payload.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
        malicious = int(stats.get("malicious", 0))
        score = min(100, malicious * 10)
        verdict = "suspicious" if malicious else "clean"
        reasons = [f"{malicious} engines flagged this indicator"] if malicious else ["No engine flagged it"]
        _store(indicator, "domain", "virustotal", score, verdict, reasons)
        return {"configured": True, "status": "ok", "indicator": indicator,
                "malicious": malicious, "risk_score": score, "verdict": verdict,
                "reasons": reasons}
    except urllib.error.HTTPError as e:
        return {"configured": True, "status": "error", "message": f"API HTTP {e.code}"}
    except Exception as e:
        return {"configured": True, "status": "error", "message": f"API unavailable: {type(e).__name__}"}


def findings(limit: int = 100) -> list[dict[str, Any]]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM threat_findings ORDER BY checked_at DESC LIMIT ?", (limit,)
        ).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["reasons"] = json.loads(d.pop("reasons_json"))
            out.append(d)
        return out


def analyze_domains(domains: list[str]) -> dict[str, Any]:
    """Run local heuristics on many domains; returns aggregate + per-domain detail."""
    results = [analyze_local(d) for d in domains if d]
    flagged = [r for r in results if r["risk_score"] >= 25]
    return {"analyzed": len(results), "flagged": len(flagged), "results": results[:100]}
