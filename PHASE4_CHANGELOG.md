# PHASE 4 CHANGELOG — IP & Location Intelligence

Backup: C:/Users/amana/BACKUP_PHASE4_20261119_145906

## Files changed
- app/core/ip_intel.py (NEW): extract only IP literals literally present in evidence; ignores private IPs; opt-in country lookup via ip-api.com; additive ip_findings table; explicit disclaimer that this is NOT the visitor's IP/location.
- app/routes.py: /ip-intel (GET/POST) extract + opt-in lookup.
- app/templates/ip_intel.html (NEW), base.html sidebar link.

## DB changes
- evidence.db: ip_findings (additive). No existing rows modified.

## Tests (real browser, isolated DB): 4/4 PASS
page + disclaimer, offline extraction, invalid IP graceful, no JS errors.

## Baseline: 83 files + 35/357/210/495 exact match.
