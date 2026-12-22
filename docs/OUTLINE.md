# Project Documentation — Outline (before build)

Source: C:\Users\amana\Browser-History-Forensics-WORK
Rule applied: only facts from README.md, FINAL_REPORT.md, PHASE0_AUDIT_REPORT.md,
PHASE1-8 changelogs, FINAL_BASELINE_COMPARE.txt and actual source code/schema.
No code, DB, uploads or secrets touched. Output only inside docs/.

## Verified facts used (numbers from source files)
- Baseline (PHASE0 + all changelogs): urls 35, visits 357, evidence 210, evidence_records 495, 83 original upload SHA-256 hashes — exact match after every phase.
- Routes (code count): 31 main blueprint + 3 auth blueprint = 34 routes (app/routes.py, app/auth_routes.py).
- Tables (CREATE TABLE IF NOT EXISTS in app/core/*.py): evidence, evidence_records, urls, visits, analysis_sessions, cases, case_evidence, custody_log, threat_findings, ip_findings, ai_interactions, investigators, case_notes, audit_log = 14 tables.
- Test counts (FINAL_REPORT.md): Phase 1 23/23 UI + 9/9 API; P2 8/8; P3 5/5; P4 4/4; P5 3/3; P6 4/4; P7 5/5; P8 29/29; P9 final 40/40.
- Phase 0 critical bugs (PHASE0_AUDIT_REPORT.md section 3): route collision on "/", missing permission/confirm & import-cancel routes, startswith date filter, upload overwrite + double save, no auth/roles/CSRF + hardcoded secret key, path traversal on download/preserve, session cookie bloat, CDN chart dependency, no bucket switch UI, stale duplicate DB.
- Optional/configurable, NOT live-tested: VirusTotal (VIRUSTOTAL_API_KEY), IP country lookup (ip-api.com), AI assistant (AI_ENABLED + AI_API_KEY). Graceful "not configured" path tested instead.
- Env var NAMES only (no values): FORENSICS_SECRET_KEY, FORENSICS_USERNAME, FORENSICS_PASSWORD, FORENSICS_TEST_DB, FORENSICS_UPLOAD_DIR, VIRUSTOTAL_API_KEY, AI_ENABLED, AI_BASE_URL, AI_MODEL, AI_API_KEY.
- Phrase used throughout: "forensic-style investigation support tool". No court-admissibility or "100% secure" claims.

## 1) docs/Project_Report.docx — section outline (target 15-25 pages)
1. Title page — title, author (Aman Dhobi, Mangalayatan University Surat), academic year 2026-27.
2. Abstract — purpose, read-only acquisition, SQLite store, SHA-256 preservation, additive development, test summary.
3. Introduction — browser history as evidence; local Flask tool; scope.
4. Problem Statement and Objectives — from Phase 0 + README; 5-6 objectives.
5. Existing System Limitations — Phase 0 bug table (critical issues, verbatim facts).
6. Proposed System — module list, phase-wise additive changes (Phase 1-8).
7. Architecture — layered diagram (SVG/PNG generated into docs/figures/): Browser → Flask routes → Templates → Core modules → SQLite; local Chart.js.
8. Tech Stack — Python, Flask, SQLite, Jinja2, Chart.js (local), Playwright, ReportLab/fpdf2, pandas/openpyxl, python-docx/pptx, PyInstaller spec.
9. Database Design — ER diagram (generated from real CREATE TABLE statements): urls→visits, evidence→evidence_records, cases→case_evidence/custody_log/case_notes, plus analysis_sessions, threat_findings, ip_findings, ai_interactions, investigators, audit_log. Entity/column table from source.
10. Module Description — one paragraph per real module: store, timeline, duplicates, analysis_sessions, custody, threat_intel, ip_intel, ai_assistant, multidevice, forensic_report, csrf, audit, auth, browser_detection.
11. Security Design — login/scrypt, role guard, CSRF 403 + audit, safe path resolver, gitignored secrets, no key in code.
12. Forensic Integrity — SHA-256 per file + per canonical record; unique timestamped filenames; single-write upload; 83-hash baseline compare; additive schema only.
13. Testing — table: phase / suite / result (real counts above); honest "not tested" note.
14. Results with screenshots — 6-8 isolated-DB Playwright screenshots with captions.
15. Limitations — from FINAL_REPORT.md section "Remaining issues": live external APIs untested, AI unverified, random key restart logout, locked profile untested, legacy scripts remain.
16. Future Scope — from README/FINAL_REPORT: deleted-history recovery, incognito detection, D3 timeline, deeper correlation (clearly labelled as proposals, not built).
17. Conclusion.
18. References — official docs (Python, Flask, SQLite, Chart.js, Playwright, NIST digital forensics concept) + project source files by name.
19. Appendix A — setup steps from README (one-command style, no credentials).
    Appendix B — environment variable NAMES only table.

## 2) docs/Project_Presentation.pptx — slide outline (15 slides, minimal text)
1. Title
2. Problem statement (Phase 0 facts)
3. Objectives
4. Existing issues (bug list, short bullets)
5. Architecture (diagram slide)
6. Tech stack (icons/text boxes)
7. Core features
8. Forensic integrity (flow diagram: upload → SHA-256 → unique name → baseline compare)
9. Security design
10. Advanced modules (cases / threats / IP / AI / compare / reports / audit)
11. Demo screenshots (2 per slide where possible)
12. Demo screenshots (continued)
13. Testing results (table of real counts)
14. Limitations and future scope
15. Conclusion + Q&A

## 3) Screenshot list (isolated test DB ONLY — FORENSICS_TEST_DB + FORENSICS_UPLOAD_DIR)
All shots already captured earlier via Playwright against testdata/test_evidence.db; will be RE-CAPTURED fresh into docs/figures/ from the isolated DB before building (no real DB/upload writes):
- fig_dashboard.png — Dashboard (Python-served, isolated DB)
- fig_browsers.png — Browser & Profile selection
- fig_cases.png — Investigation Cases
- fig_threats.png — Threat Intel
- fig_assistant.png — AI Assistant (default-OFF state)
- fig_reports.png — Forensic Reports page
- fig_audit.png — Audit Log
- fig_ipintel.png — IP Intel
- fig_team.png — Team & Roles
- fig_timeline.png — Timeline
Screenshots will be checked for real-data leakage before embedding: no real browsing URLs, no credentials, no auth.json content, no API keys. Captions mention "isolated test database".

## 4) Diagrams to generate (clean, no overlap, render-checked)
- docs/figures/architecture.png — layered boxes, short labels only.
- docs/figures/er_diagram.png — entities with PK/FK markers from real schema, straight connector lines.
- docs/figures/integrity_flow.png — 5-step horizontal flow.
Render check: for PPTX use python-pptx structural check + (if LibreOffice available) PDF/PNG render; for DOCX use python-docx image/heading counts + package validation. If LibreOffice is absent, state that plainly and rely on structural verification.

## 5) Safety and verification plan
- Never open/write real evidence.db, browser_history_store.db, uploads/ in write mode; screenshots use FORENSICS_TEST_DB/FORENSICS_UPLOAD_DIR only.
- After both files are built: run existing read-only baseline tool (phase1_baseline.py <out> or equivalent read-only manifest) and show output; confirm 83 hashes + 35/357/210/495 unchanged.
- Final answer: exact paths + verification output, short Hinglish.
