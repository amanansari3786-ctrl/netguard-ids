# PHASE 0 — AUDIT REPORT (pre-upgrade)
Project: Browser-History-Forensics-WORK
Date: 2026-11-19
Backup: C:/Users/amana/Browser-History-Forensics-WORK-PREUPGRADE-20261119_194259 (141 MB, full copy)

## 1. CURRENT STATE
Flask 3.1.3 app, Python 3.14 venv. Entry: app.py -> create_app() -> app/routes.py blueprint.
Tabs/pages: Dashboard (/), Browser select, Upload, Evidence, Investigate, Timeline, Reports, Settings.
Two SQLite DBs:
  - browser_history_store.db : urls(35), visits(357)  [legacy unified store]
  - evidence.db             : evidence(210), evidence_records(495) [chain of evidence]
Uploads: 100+ original files preserved in uploads/. Reports: CSV/PDF in reports/.
College_Submission/ contains existing DOCX/PPTX/PDF (untouched).

## 2. WORKING FEATURES (verified by code + route map)
- CSV/JSON upload -> parse -> SHA-256 -> evidence DB record + preserved original.
- SHA-256 per evidence file + per record hash.
- Dashboard with counters derived from real records (no hardcoded stats).
- Search, date/domain filters, sorting, pagination.
- Chronological timeline (hour/day buckets), top domains/titles, frequency/repeat stats.
- CSV + PDF export via reportlab.
- Local browser import: Chrome/Edge/Brave via chromium adapter, Firefox via places.sqlite.
- Evidence list/detail views with category separation (local / external / test).
- /api/records JSON endpoint.

## 3. BUGS / GAPS IDENTIFIED
CRITICAL:
1. ROUTE COLLISION: app/__init__.py defines @app.route("/") home() AND blueprint defines @main.route("/") index(). Flask resolves both; home() is effectively dead/unreachable. Root page is index (dashboard).
2. BROKEN LINKS: permission.html posts to /permission/confirm and /import-cancel — neither route exists. Template is unused (dead file), but remains a broken artifact.
3. TIMESTAMP FILTER BUG (index route): start/end filters use r['timestamp'].startswith(start). End filter with same-day time never matches; start must be exact prefix. Investigate route uses proper >= <= comparison instead.
4. UPLOAD OVERWRITE: /upload and / save originals to UPLOAD_DIR / secure_filename(filename). Re-uploading same name silently overwrites the "preserved original" (breaks forensic integrity). Must use unique timestamped names.
5. DUPLICATE SAVE: /upload saves the uploaded file twice (lines 457 and 461).
6. NO AUTH AT ALL: no login, no roles, no CSRF. SECRET_KEY hardcoded "browser-history-forensics-demo-key". Every page/route is open.
7. NO PATH VALIDATION on /download/<path:filename> and /evidence/preserve?src= — UPLOAD_DIR / filename with path traversal possible via ../ (secure_filename not applied on these endpoints).
8. SESSION SIZE LIMIT: browse_local stores full records in Flask cookie session; large histories exceed 4KB cookie limit -> silent failures.
9. NO EXTERNAL APIs: VirusTotal, IP geolocation, AI assistant, chain-of-custody, cases, risk scoring all absent.
10. SQLite DBs: evidence.db has 210 evidence entries, most "legacy-unified-store" duplicates created by earlier test scripts; must preserve as-is (no deletion per rules).
11. app/browser_history_store.db (inside app/) is a stale duplicate copy of the root DB.
12. Charts depend on CDN chart.js (offline use fails silently). Complex forensic charts need local rendering or graceful fallback.
13. No daily/weekly/monthly chart granularity switch in UI (timeline has bucket param in code but not exposed).

## 4. IMPLEMENTATION PLAN (phase-by-phase, upgrade in place)
P0 DONE: full inspection + backup. (this report)
P1 Core: fix bugs 1-5, 7, 8 (server-side store for session records), expose daily/weekly/monthly buckets, duplicate detection display, DB-backed live stats. Test via browser UI.
P2 Evidence: add chain_of_custody, integrity_log, case_id/evidence_id, investigator fields, verify-hash endpoint, working-copy analysis. Test via UI.
P3 Threat Intel: local heuristic suspicious URL rules (no network call by default); optional VirusTotal via env var VT_API_KEY only when configured; risk score + explanation API. Never auto-visit URLs.
P4 IP Intel: extract IPs found in evidence text only (regex), label as "inferred from evidence", optional offline ASN/country lookup; no fabricated visitor IP.
P5 AI Assistant: provider-agnostic adapter (OpenAI-compatible base URL + key from env), works with OpenAI/Groq/Ollama/local; prompt grounded only in real DB facts, labels assumptions; graceful disabled state when no key.
P6 Cases: cases table, case_id, notes, status, multi-evidence association, timeline compare endpoint, investigators + roles.
P7 Reports: professional PDF (case info, hashes, timeline, findings, charts, methodology, limitations, conclusion), CSV/JSON export.
P8 UI/Security: dark cyber theme via CSS only (no new deps), sidebar, login + roles, CSRF token, secure uploads, audit log, path traversal fix. New deps only if essential (requests for optional APIs; stdlib urllib alternative preferred).
P9 Testing: real browser through every nav link, upload, verify, search, charts, reports, restart persistence.

## 5. RISK / MIGRATION NOTE
Adding tables to evidence.db is additive (CREATE TABLE IF NOT EXISTS) — no existing row is modified or deleted. All 210 evidence entries + 495 records + uploads/ + reports/ preserved. Backup exists before any change.
