# PHASE 5 CHANGELOG — AI Investigation Assistant

Backup: C:/Users/amana/BACKUP_PHASE5_20261119_150140

## Files changed
- app/core/ai_assistant.py (NEW): default-OFF, provider-agnostic (OpenAI-compatible base URL/model via env), grounded prompt from real DB facts, labels assumptions, never sends evidence files, graceful not-configured state; additive ai_interactions log.
- app/routes.py: /assistant (GET/POST).
- app/templates/assistant.html (NEW), base.html sidebar link.

## DB changes
- evidence.db: ai_interactions (additive). No existing rows modified.

## Tests (real browser, isolated DB): 3/3 PASS
page shows OFF + disclosure, graceful "no data sent" on ask, no JS errors.
Live AI call NOT tested (no API key — correctly not configured; no paid service used).

## Baseline: 83 files + 35/357/210/495 exact match.
