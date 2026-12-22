# PHASE 2 CHANGELOG — Cases & Chain of Custody

Backup: C:/Users/amana/BACKUP_PHASE2_20261119_145230

## Files changed
- app/core/custody.py (NEW): cases, case_evidence, custody_log tables (additive CREATE TABLE IF NOT EXISTS); case create/list/status/notes/link, evidence link, custody logging and retrieval.
- app/routes.py: /cases (GET/POST), /cases/<case_id> (GET/POST) with status, note, link actions; auto `evidence_imported` custody event on both upload paths; custody log passed to evidence detail.
- app/templates/cases.html, case_detail.html (NEW): case list/create and case detail with status, notes, evidence linking, custody events.
- app/templates/evidence_detail.html: Chain of Custody table.
- app/templates/base.html: Cases sidebar link.

## DB changes (additive only)
- evidence.db: cases, case_evidence, custody_log. No existing row modified.

## Tests (real browser, isolated DB)
phase2_ui_tests.py: 8/8 PASS (cases page, create, status, note, link, custody event, custody on evidence detail, no JS errors).

## Baseline after phase
83 upload hashes, urls 35, visits 357, evidence 210, evidence_records 495 — all exact match.
