# PHASE 8 CHANGELOG — UI & Security Hardening (COMPLETE)

Backup: C:/Users/amana/BACKUP_PHASE8_20261119_151237

## Files changed
- app/core/csrf.py (NEW): session-bound CSRF token, constant-time compare.
- app/core/audit.py (NEW): additive audit_log table; log()/recent() helpers.
- app/__init__.py: global POST guard (viewer read-only + CSRF check → 403 with audit entry), inject_csrf context processor (fixed missing `session` import), `abort`/`flash` imports fixed.
- app/auth_routes.py: login success written to audit log.
- app/templates/*.html: hidden csrf_token added to every POST form (13 templates).
- app/templates/audit.html (NEW), base.html Audit Log link.
- app/static/css/style.css: professional form/table/badge dark-theme polish.

## DB changes (additive only)
- evidence.db: audit_log (id, timestamp, actor, action, detail). No existing rows modified.

## Bugs found and fixed during regression
1. inject_csrf context processor used `session` without import → /login 500. Fixed.
2. CSRF guard called `abort` without import → rejected POST returned 500 instead of 403. Fixed.

## Tests (real browser, isolated DB): 29/29 PASS
login 200, wrong password, login, csrf token present, no-token POST → 403, bad-token POST → 403, valid form POST, audit page/login/csrf entries/no secrets, CSV upload, JSON upload, same-name duplicate, date filter, day/week/month buckets, PDF/CSV/JSON export, traversal 404, threats/IP/assistant/team/compare pages, no JS errors.

## Baseline (real data, read-only)
83 upload hashes, urls 35, visits 357, evidence 210, evidence_records 495 — all exact match.
