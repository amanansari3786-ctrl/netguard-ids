# PHASE 3 CHANGELOG — URL & Threat Intelligence

Backup: C:/Users/amana/BACKUP_PHASE3_20261119_145556

## Files changed
- app/core/threat_intel.py (NEW): offline heuristics (no URL visiting), opt-in VirusTotal via VIRUSTOTAL_API_KEY only; additive threat_findings table; only domain/IP indicators sent, never files/history.
- app/routes.py: /threats (GET/POST) offline scan + opt-in reputation check with DB fallback for domains.
- app/templates/threats.html (NEW): findings table, config status, explicit "opt-in" copy.
- app/templates/base.html: Threat Intel sidebar link.

## DB changes (additive only)
- evidence.db: threat_findings + unique index idx_threat_indicator. No existing rows touched.

## Tests (real browser, isolated DB): 5/5 PASS
threats page, not-configured state, offline scan, graceful no-key, no JS errors.

## Baseline: 83 files + 35/357/210/495 all exact match.
