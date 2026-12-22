"""Phase 5: provider-agnostic AI investigation assistant.

DEFAULT OFF. Opt-in by env AI_ENABLED=1 plus AI_API_KEY and optional AI_BASE_URL
(OpenAI-compatible chat/completions). No data leaves the machine unless the
user explicitly enables it AND clicks Generate — the UI says exactly what is sent.

Prompt is grounded ONLY in facts read from the local DB; the system prompt requires
labelling assumptions and forbids fabricated evidence. If no key/endpoint is
configured, every call returns a clear 'not configured' status — never crashes.
"""
from __future__ import annotations

import json
import os
import sqlite3
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from app.core.paths import evidence_db_path

ENABLE_ENV = "AI_ENABLED"
KEY_ENV = "AI_API_KEY"
BASE_ENV = "AI_BASE_URL"
MODEL_ENV = "AI_MODEL"
DEFAULT_BASE = "https://api.openai.com/v1"
SCHEMA = """
CREATE TABLE IF NOT EXISTS ai_interactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at  TEXT NOT NULL,
    question    TEXT NOT NULL,
    facts_digest TEXT NOT NULL DEFAULT '',
    response    TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT ''
);
"""


def configured() -> bool:
    return (os.environ.get(ENABLE_ENV, "").strip().lower() in ("1", "true", "yes")
            and bool(os.environ.get(KEY_ENV, "").strip()))


def offline_available() -> bool:
    """Offline assistant is always available — no key, no network, no data egress."""
    return True


def status_text() -> str:
    if configured():
        return f"AI assistant is ON ({os.environ.get(MODEL_ENV, 'default model')})."
    return ("Offline assistant is ACTIVE — answers are generated locally from "
            "evidence facts only. No API key, no network, no data leaves this PC. "
            f"Set {ENABLE_ENV}=1 and {KEY_ENV} for a generative model (optional).")


def _offline_answer(question: str) -> str:
    """Deterministic, grounded answer built only from real DB facts."""
    from urllib.parse import urlparse
    q = question.strip().lower()
    facts = _facts()
    lines = []
    if any(k in q for k in ("summar", "summary", "summary", "kya", "what", "overview", "summary")):
        lines.append("CONFIRMED FACTS (from local evidence DB):")
        lines.append(f"- Evidence items: {facts['evidence_items']}")
        lines.append(f"- Evidence records: {facts['evidence_records']}")
        if facts["top_domains"]:
            lines.append("- Most visited domains: " + ", ".join(facts["top_domains"][:5]))
        lines.append("ASSUMPTION: none — these are direct database counts.")
    elif any(k in q for k in ("suspicious", "risk", "threat", "san")):
        suspect = [r for r in facts["recent_records"]
                   if any(x in r["url"].lower() for x in ("localhost", "tenable", "nessus"))]
        lines.append("CONFIRMED FACTS (recent records with locally-relevant indicators):")
        lines += [f"- {r['timestamp'][:19]} {urlparse(r['url']).netloc}" for r in suspect[:5]] or ["- none in the recent sample."]
        lines.append("ASSUMPTION: domain names alone do not prove malicious intent.")
    elif any(k in q for k in ("time", "date", "when", "kab")):
        if facts["recent_records"]:
            lines.append("CONFIRMED FACTS (newest records):")
            lines += [f"- {r['timestamp'][:19]} {r['domain']}" for r in facts["recent_records"][:5]]
        else:
            lines.append("No timestamped records available.")
    else:
        lines.append("OFFLINE ANSWER: I can summarise evidence counts, list recent "
                     "timestamps/domains and highlight locally-observed URL indicators. "
                     "Ask e.g. 'summarize activity', 'show recent timestamps', or "
                     "'any suspicious URLs?'. All answers come from the local DB only.")
        lines.append("ASSUMPTION: none — no external data was used.")
    return "\n".join(lines)


def _facts(limit: int = 500) -> dict[str, Any]:
    """Read grounded facts from the real DB — never invent anything."""
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        evidence = conn.execute("SELECT COUNT(*) FROM evidence").fetchone()[0]
        records = conn.execute("SELECT COUNT(*) FROM evidence_records").fetchone()[0]
        domains = [r[0] for r in conn.execute(
            "SELECT domain FROM evidence_records WHERE domain != '' "
            "GROUP BY domain ORDER BY COUNT(*) DESC LIMIT 10")]
        window = [dict(r) for r in conn.execute(
            "SELECT url, title, timestamp, domain FROM evidence_records "
            "ORDER BY timestamp DESC LIMIT ?", (min(limit, 50),))]
    finally:
        conn.close()
    return {
        "evidence_items": evidence,
        "evidence_records": records,
        "top_domains": domains,
        "recent_records": window,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


SYSTEM = (
    "You are a forensic assistant. Use ONLY the facts provided. Never fabricate "
    "evidence, URLs, timestamps or conclusions. Clearly separate CONFIRMED FACTS "
    "from ASSUMPTIONS and mark any inference as such. If information is missing, "
    "say so. Keep the answer short and factual."
)


def ask(question: str, send_records: bool = False) -> dict[str, Any]:
    if not configured():
        answer = _offline_answer(question)
        conn = sqlite3.connect(str(evidence_db_path()))
        try:
            conn.executescript(SCHEMA)
            conn.execute(
                "INSERT INTO ai_interactions (created_at,question,facts_digest,response,status) "
                "VALUES (?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(timespec="seconds"),
                 question.strip(), "offline", answer, "offline"),
            )
            conn.commit()
        finally:
            conn.close()
        return {"status": "offline", "response": answer, "sent": []}
    if not question.strip():
        return {"status": "error", "response": "Question is empty."}
    facts = _facts()
    if not send_records:
        facts.pop("recent_records", None)  # by default only aggregates leave the machine
    user = (
        f"Investigator question: {question.strip()}\n\n"
        f"Grounded facts from local evidence DB (JSON):\n{json.dumps(facts, ensure_ascii=False)}"
    )
    base = os.environ.get(BASE_ENV, DEFAULT_BASE).rstrip("/")
    model = os.environ.get(MODEL_ENV, "gpt-4o-mini")
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": SYSTEM},
                     {"role": "user", "content": user}],
        "temperature": 0,
    }).encode("utf-8")
    try:
        req = urllib.request.Request(
            base + "/chat/completions", data=payload,
            headers={"Content-Type": "application/json",
                     "Authorization": "Bearer " + os.environ[KEY_ENV].strip()},
        )
        with urllib.request.urlopen(req, timeout=45) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        answer = data["choices"][0]["message"]["content"].strip()
        status = "ok"
    except urllib.error.HTTPError as e:
        answer, status = f"Provider returned HTTP {e.code}.", "error"
    except Exception as e:
        answer, status = f"Provider unavailable: {type(e).__name__}.", "error"
    conn = sqlite3.connect(str(evidence_db_path()))
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO ai_interactions (created_at,question,facts_digest,response,status) "
            "VALUES (?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"),
             question.strip(), json.dumps(facts.keys()), answer, status),
        )
        conn.commit()
    finally:
        conn.close()
    return {"status": status, "response": answer, "sent": list(facts.keys())}


def history(limit: int = 20) -> list[dict[str, Any]]:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        conn.executescript(SCHEMA)
        return [dict(r) for r in conn.execute(
            "SELECT * FROM ai_interactions ORDER BY id DESC LIMIT ?", (limit,))]
    finally:
        conn.close()
