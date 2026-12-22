# Browser History Forensics — Cyber Investigation Platform

Flask-based, local digital-forensics platform. Upgraded in place from the
Timeline Generator (see PHASE0_AUDIT_REPORT.md and PHASE*_CHANGELOG.md).

## Features
- Investigation dashboard with database-backed live statistics
- CSV / JSON evidence upload, Chrome / Edge / Firefox local import (read-only)
- Chronological timeline (hour / day / week / month), search, inclusive date filters
- Duplicate detection (read-only), most-visited domains, offline charts (bundled Chart.js)
- Evidence SHA-256 preservation + chain-of-custody audit trail
- Investigation cases, investigator notes, roles (admin / investigator / viewer)
- Multi-device timeline comparison (shared domains)
- Offline URL heuristics; opt-in VirusTotal reputation (key required)
- Evidence-derived IP extraction; opt-in country lookup (external)
- AI investigation assistant — OFF by default; provider-agnostic OpenAI-compatible
- Professional PDF / CSV / JSON forensic reports + legacy exports
- Single-user login, CSRF protection, audit log, secure downloads

## Setup
```bash
cd C:/Users/amana/Browser-History-Forensics-WORK
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python app.py
```
Open http://127.0.0.1:5000. On first visit go to `/setup` and create a password
(8+ chars). Stored as a Werkzeug hash in gitignored `auth.json`; no plaintext secret.
`auth.json` is NOT committed — a fresh clone has no account, so `/setup` appears
automatically on first run. The demo password `TestPass123` appears only in the
test scripts as an env-var fallback; set `FORENSICS_USERNAME` /
`FORENSICS_PASSWORD` to use different test credentials.
Alternatively seed it non-interactively: set `FORENSICS_USERNAME` + `FORENSICS_PASSWORD`.

## Environment variables (all optional)
| Variable | Purpose |
|---|---|
| `FORENSICS_SECRET_KEY` | Stable session signing key. If unset, a random per-process key is used (sessions expire on restart). |
| `FORENSICS_USERNAME`, `FORENSICS_PASSWORD` | First-run credential seeding (only if `auth.json` absent). |
| `FORENSICS_TEST_DB` | Test-only: alternate evidence database path. Never set in production. |
| `FORENSICS_UPLOAD_DIR` | Test-only: alternate upload folder. Never set in production. |
| `VIRUSTOTAL_API_KEY` | Enables opt-in reputation checks (domains/IPs only; no files/history sent). |
| `AI_ENABLED=1`, `AI_API_KEY` | Enables the AI assistant (OFF by default). |
| `AI_BASE_URL`, `AI_MODEL` | Any OpenAI-compatible provider endpoint/model (default api.openai.com / gpt-4o-mini). |

No API key is stored in code, DB, logs or reports. `.env` is gitignored.
The app never visits URLs automatically. AI sends aggregates only unless the
user explicitly ticks "include recent records"; evidence files are never sent.

## Run tests (isolated — never touches real evidence)
```bash
.venv/Scripts/python run_isolated_tests.py api     # API-level, resets test DB
# Browser UI (start the isolated server first):
set FORENSICS_TEST_DB=<project>/testdata/test_evidence.db
set FORENSICS_UPLOAD_DIR=<project>/testdata/uploads
set FORENSICS_SECRET_KEY=isolated_test_key_phase1
.venv/Scripts/python -c "from app import create_app; create_app().run(port=5000)"
.venv/Scripts/python phase9_final_regression.py   # 40 checks
```
`phase1_baseline.py <output>` prints SHA-256 of all uploads + row-content
checksums of the four core tables; compare with `PHASE1_BASELINE_MANIFEST.txt`.

## Backup / restore
- `phase_backup.py <phase>` copies both DBs + uploads into a timestamped folder with SHA256SUMS.txt.
- Full pre-upgrade copy: `Browser-History-Forensics-WORK-PREUPGRADE-20261119_194259`.
- Phase 1 pre-core backup: `PHASE1_PRECORE_BACKUP-20261119_194847`.
- To restore: stop the server, copy `evidence.db` / `browser_history_store.db` / `uploads/` from a backup folder back into the project. Additive tables are safe; a restored DB simply lacks newer features' tables until they are touched again (they self-create).

## Legal / limitations
Educational/lab use. Analyse only history you own or are authorised to examine.
Browser history is incomplete by nature (deletions, private mode, other devices).
No user identity or precise location can be concluded from this data alone.
Heuristic threat findings are observations, not proof. AI output is unverified.

Baseline (protected): urls 35, visits 357, evidence 210, evidence_records 495,
83 original upload hashes. See `PHASE1_BASELINE_MANIFEST.txt`.
