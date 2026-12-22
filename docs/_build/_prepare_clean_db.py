# -*- coding: utf-8 -*-
"""Prepare a fully dummy analysis-session DB copy for screenshot capture.
Source: current testdata/test_evidence.db; output: testdata/figures_clean_test.db.
Only the copy is written; real evidence.db / uploads/ are never opened for write.
"""
import json, sqlite3, shutil, hashlib, re
from pathlib import Path

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
SRC = ROOT / "testdata/test_evidence.db"
DST = ROOT / "testdata/figures_clean_test.db"
shutil.copy2(SRC, DST)

DUMMY = [
    {"url": "https://example.com/", "title": "Example Home", "timestamp": "2026-11-20 09:05:11", "domain": "example.com", "source_browser": "Example Browser", "source_profile": "Test Profile", "visit_count": 3},
    {"url": "https://example.com/docs", "title": "Example Docs", "timestamp": "2026-11-20 09:18:22", "domain": "example.com", "source_browser": "Example Browser", "source_profile": "Test Profile", "visit_count": 1},
    {"url": "https://example.org/news", "title": "Sample News", "timestamp": "2026-11-20 10:02:33", "domain": "example.org", "source_browser": "Example Browser", "source_profile": "Test Profile", "visit_count": 2},
    {"url": "https://example.net/login", "title": "Sample Portal", "timestamp": "2026-11-20 10:25:44", "domain": "example.net", "source_browser": "Example Browser", "source_profile": "Test Profile", "visit_count": 1},
    {"url": "https://test.invalid/report", "title": "Test Report", "timestamp": "2026-11-20 11:11:55", "domain": "test.invalid", "source_browser": "Example Browser", "source_profile": "Test Profile", "visit_count": 1},
]
c = sqlite3.connect(str(DST))
cur = c.cursor()
cur.execute("DELETE FROM analysis_sessions")
cur.execute("INSERT INTO analysis_sessions (token,records_json,source_json,created_at) VALUES (?,?,?,?)",
            ("docs_dummy_session", json.dumps(DUMMY), json.dumps({"browser": "Example Browser", "profile": "Test Profile"}), "2026-11-20 11:30:00"))
cur.execute("DELETE FROM threat_findings")
for i, (ind, verdict, score) in enumerate([("example.org", "suspicious", 45), ("example.net", "clean", 0)], 1):
    cur.execute("INSERT INTO threat_findings (id,indicator,kind,source,risk_score,verdict,reasons_json,checked_at) VALUES (?,?,?,?,?,?,?,?)",
                (i, ind, "domain", "local_heuristic", score, verdict, json.dumps(["Dummy offline test finding"]), "2026-11-20 11:31:00"))
cur.execute("DELETE FROM ip_findings")
cur.execute("INSERT INTO ip_findings (ip,source,country,asn,isp,note,checked_at) VALUES (?,?,?,?,?,?,?)",
            ("192.0.2.10", "evidence_text", "", "", "", "Dummy IP from test evidence. Not the visitor IP.", "2026-11-20 11:32:00"))
c.commit()

cleanup = {
    "evidence": "DELETE FROM evidence",
    "evidence_records": "DELETE FROM evidence_records",
    "audit_log": "DELETE FROM audit_log",
    "custody_log": "DELETE FROM custody_log",
    "ai_interactions": "DELETE FROM ai_interactions",
}
for table, sql in cleanup.items():
    cur.execute(sql)
cur.execute("DELETE FROM case_evidence")
cur.execute("DELETE FROM case_notes")
cur.execute("DELETE FROM cases")
cur.execute("INSERT INTO cases (case_id,title,status,investigator,notes,created_at,updated_at) VALUES (?,?,?,?,?,?,?)",
            ("DOC CASE 01", "Sample Documentation Case", "in_progress", "demo", "Dummy case for screenshots only", "2026-11-20 11:33:00", "2026-11-20 11:33:00"))
c.commit()
c.execute("VACUUM")  # purge freelist pages containing deleted real data
c.close()

# Verify: no real domain / real file path / real IP in the copy
b = DST.read_bytes()
for bad in [b"google.com", b"chatgpt.com", b"chat.openai.com", b"openbugbounty", b"Browser-History-Forensics-WORK", b"151.0.0.0", b"1.0.1.1", b"youtube.com", b"wikipedia.org", b"github.com", b"stackoverflow.com"]:
    if bad.lower() in b.lower():
        raise SystemExit("LEAK in test DB copy: " + bad.decode())
print("OK clean DB copy:", DST, DST.stat().st_size, "sha256", hashlib.sha256(b).hexdigest()[:16])
