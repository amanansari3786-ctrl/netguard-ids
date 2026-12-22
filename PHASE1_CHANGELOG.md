# PHASE 1 CHANGELOG — Browser History Forensics → Forensics Platform

Date: 2026-11-19
Backup before code: C:/Users/amana/PHASE1_PRECORE_BACKUP-20261119_194847
Base backup: C:/Users/amana/Browser-History-Forensics-WORK-PREUPGRADE-20261119_194259

## Baseline
- PHASE1_BASELINE_MANIFEST.txt — SHA-256 of 83 original uploads + row counts/content checksums.
- Baseline rows: urls=35, visits=357, evidence=210, evidence_records=495.

## Files changed (why)
| File | Change / reason |
|---|---|
| app/__init__.py | Removed duplicate "/" route (home() → /welcome). Added auth blueprint, login guard (before_request), SECRET_KEY from FORENSICS_SECRET_KEY env or random per-process (no hardcoded secret), secure cookie flags. |
| app/routes.py | Tasks 1-5, 7-11: permission routes; inclusive date filter helper `_ts_in_range`; unique upload filenames (`_store_uploaded_original` = UTC stamp + SHA-256 prefix, single write, duplicate hash flag); safe path resolver `_safe_path`; DB-backed record store helpers (`_current_records`/`_set_records`); read-only duplicate count; timeline bucket/filter support; DB-backed live stats. |
| app/core/store.py | query_filtered(): inclusive end date (`<= YYYY-MM-DD 23:59:59`), start normalised to space-separated timestamps. |
| app/core/timeline.py | Added "week" bucket (Monday-start) alongside hour/day/month. |
| app/core/analysis_sessions.py | NEW: analysis_sessions table (additive CREATE TABLE IF NOT EXISTS). Stores large working record sets server-side; cookie holds only a token. |
| app/core/duplicates.py | NEW: read-only SHA-256 fingerprint (url|timestamp|browser) with group/count reporting. Nothing deleted or modified. |
| app/auth.py | NEW: single-user credential store (Werkzeug scrypt hash in gitignored auth.json); env seeding (FORENSICS_USERNAME/PASSWORD); no plaintext secrets. |
| app/auth_routes.py | NEW: /setup, /login, /logout, login_required with safe local-only redirect. |
| app/templates/login.html, setup.html | NEW: sign-in and first-run setup screens. |
| app/templates/base.html | Added Investigate, Timeline, PDF Report, Settings, Logout links. |
| app/templates/index.html | Local Chart.js path; duplicate-groups stat; DB stats (DB Visits / Evidence Items / Evidence Records). |
| app/templates/timeline.html | Local Chart.js path; bucket selector (hour/day/week/month); dynamic labels; date filters now applied. |
| app/static/vendor/chart.umd.min.js | NEW: Chart.js 4.4.0 bundled locally (205 KB) — charts work offline, no CDN. |
| .gitignore | NEW: auth.json, .env, *.key, *.pem, __pycache__, .venv ignored. |
| app.py | debug=False (debug reloader changed random SECRET_KEY and invalidated sessions). |
| phase1_baseline.py | NEW: reproducible SHA-256 manifest + row-content checksum tool. |
| phase1_ui_tests.py | NEW: Playwright real-browser UI test suite (23 tests). |
| PHASE0_AUDIT_REPORT.md | Phase 0 audit (previous step). |

## Database changes (additive only)
- evidence.db: added `analysis_sessions(token TEXT PRIMARY KEY, records_json TEXT NOT NULL, source_json TEXT NOT NULL DEFAULT '{}', created_at TEXT NOT NULL DEFAULT (datetime('now')))`. No existing row touched.
- No ALTER TABLE, no DELETE, no UPDATE on existing rows. browser_history_store.db completely unchanged (file hash 98DC1635... same).

## Test results (REAL browser — Playwright Chromium 159)
23/23 PASS:
- guest redirect, wrong password, correct login, logout, logged-out guard
- sidebar nav links (6), timeline buckets day/week/month + selector form
- same-name upload twice: 2 distinct files, duplicate flagged, no overwrite
- inclusive date filter page, local Chart.js (no CDN requests), traversal 404, no JS console errors
- post-restart dashboard + DB stats + evidence page OK

## Final comparison
- Original 83 uploads: ALL SHA-256 unchanged (verified against baseline manifest).
- urls 35 and visits 357: same row count AND same content checksum.
- evidence 210→217 and evidence_records 495→2555: increased ONLY by the real UI upload tests (same-name x2 via test_client + 2x via browser, plus a 2,000-record large-history test). No original row was edited or deleted.
- New files: 7 test-generated uploads (kept as real evidence, not fabricated; each has a real SHA-256).

## Remaining / known notes
- Random SECRET_KEY (when FORENSICS_SECRET_KEY is unset) invalidates sessions on server restart by design; set the env var for a stable key in production. This was also the reason debug mode was disabled in app.py.
- Chain-of-custody / VirusTotal / IP intel / AI / cases (Phases 2-9) intentionally NOT started.
