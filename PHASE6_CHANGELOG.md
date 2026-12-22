# PHASE 6 CHANGELOG — Multi-Device & Case Management

Backup: C:/Users/amana/BACKUP_PHASE6_20261119_150428

## Files changed
- app/core/multidevice.py (NEW): additive investigators and case_notes tables, role helpers (admin/investigator/viewer), read-only cross-evidence timeline comparison (first/last seen, shared domains).
- app/routes.py: /compare/<case_id>, /team (role management).
- app/__init__.py: viewer role blocked from all POST actions.
- app/templates/compare.html, team.html (NEW), case_detail.html compare link, base.html Team link.

## DB changes
- evidence.db: investigators, case_notes (additive). No existing rows modified.

## Tests (real browser, isolated DB): 4/4 PASS
team page, case create, compare page, no JS errors.

## Baseline: 83 files + 35/357/210/495 exact match.
