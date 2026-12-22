# Step 1 — Baseline Investigation (read-only)

Project: C:/Users/amana/Browser-History-Forensics-WORK
Scope: read-only. No row, file, upload, DB or source was modified. No delete/restore was performed.
Sources: FINAL_BASELINE_COMPARE.txt (baseline manifest), uploads/, evidence.db, browser_history_store.db, app/routes.py, app/templates/index.html, app/core/forensics.py.

## 1. Difference found — evidence.db

Baseline (FINAL_BASELINE_COMPARE.txt): evidence 210 rows, evidence_records 495 rows.
Live now: evidence 212, evidence_records 496 (content checksums of the baseline rows are unchanged; only additions).

### 1.1 The two added evidence rows

Both were created by the same dummy click-test upload (`bhf_click_test.csv`, one row `https://example.com/clicktest`, title `Click Test`, visit time `2026-11-23 10:00:00`).

| # | evidence id | original name | SHA-256 (full) | prefix | created_at (UTC) | source | route / action |
|---|---|---|---|---|---|---|---|
| 1 | 71e9f8874d9043a18e72f42fd692c468 | bhf_click_test.csv | 51F2D740626638D5E4C7BED778175710BB2132F6936913E6AA36B30655449524 | 51F2D7406266 | 2026-11-23T15:03:01Z | external_upload | POST / (dashboard upload form) -> `_store_uploaded_original()` -> `create_evidence()` in app/routes.py lines 198-245. Login in audit_log id 66 at 2026-11-23T15:03:00+00:00 (1 second earlier). |
| 2 | 17b1b8ae164f4ae193667221c466aad3 | bhf_click_test.csv | 51F2D740626638D5E4C7BED778175710BB2132F6936913E6AA36B30655449524 | 51F2D7406266 | 2026-11-23T15:05:11Z | external_upload | Same flow, second upload of the same file. Login in audit_log id 67 at 2026-11-23T15:05:10+00:00. Custody event id 3 records `evidence_imported` with the same SHA-256 (duplicate hash). |

Why "duplicate hash" yet two rows: `_store_uploaded_original()` only marks `is_dup` when an identical SHA-256 already exists; it does not block a new import. Every upload writes a new timestamped file and a new evidence row (app/routes.py lines 138-166, 198-245).

### 1.2 The one added evidence record

| evidence_records id | parent evidence id | url | timestamp | record_hash prefix | created_at (UTC) | route / action |
|---|---|---|---|---|---|---|
| bf7fcfc0ccf649a79c5b94f50c9ca502 | 17b1b8ae164f4ae193667221c466aad3 | https://example.com/clicktest | 2026-11-23 10:00:00 | 96F421EF8F4F2BA6 | 2026-11-23T15:05:11Z | Same POST / upload import loop (app/routes.py lines 242+): one canonical record written per parsed CSV/JSON row. The 15:03 upload produced no record row (its `total_records` is 1 but no matching record was found with its evidence id) — it only added an evidence item. |

Note: `original_name`, file content and URL shown above are dummy/example values, not real browsing data. No real URL was read or written during this investigation.

## 2. uploads/ comparison

Method: parsed all 83 `SHA-256 size path` entries from FINAL_BASELINE_COMPARE.txt, recomputed SHA-256 of every file currently in uploads/ (85 files), compared sets.

- 83/83 baseline hashes: MATCH (zero missing, zero changed).
- 2 new files after the baseline (both 84 bytes, identical content, SHA-256 prefix 51F2D7406266):
  - uploads/20261123_150301_061986_51F2D7406266_bhf_click_test.csv (mtime 2026-11-23 20:33)
  - uploads/20261123_150511_024852_51F2D7406266_bhf_click_test.csv (mtime 2026-11-23 20:35)
- These names match the timestamped unique-name scheme `UTCstamp_sha256prefix_sanitized-original` from `_store_uploaded_original()`, confirming they came from the two dashboard uploads above. Nothing was deleted, overwritten or restored.
- Protected legacy store unchanged: browser_history_store.db urls 35, visits 357 (exact baseline counts).

## 3. Row-content checksums (canonical JSON, same algorithm as phase1_baseline.py)

| table | baseline | now | result |
|---|---|---|---|
| evidence | 210 / D131D9069F6E8F5EE3EDE832347C93246EEA25744AEFDF80CF9D2E5631F0DC90 | 212 / 70C6F623D374FCC9CB0DA0DE51FF36D05A69DD64A764AF855066C67209F97FFA | changed only by the 2 appended rows |
| evidence_records | 495 / 15C45489F331901FA2D5A5F3EE2E656F2D6C979DF351A3E6413D7F6AFC2A08FF | 496 / BFC66892A758666668BE36D50CE3AEA998E6E214B1D4DA98F2AB9F2133187C33 | changed only by the 1 appended row |

## 4. Dashboard counter explanation (code-backed, no code change)

All four numbers come from the dashboard `index()` in app/routes.py and are rendered by app/templates/index.html. They intentionally use different scopes:

| Counter seen on dashboard | Template location | Source / code | Scope |
|---|---|---|---|
| "357 Records" (stat card) | index.html line 82 `summary.total`; "Store records" at line 88 uses `summary.stored_total` | `summary["total"] = len(filtered)` and `stored_total = len(filtered)` (routes.py 433, 456). `filtered` = working record set after search/date/domain/browser filters applied to the active analysis session; default = the protected legacy dataset of 357 visits. "DB Visits 357" at line 96 is separate: `store_count_legacy(lconn)` reads the legacy browser_history_store.db visits table (routes.py 438). | ACTIVE FILTERED working set (not all DB rows, not a fixed 50-page). With no filter it equals 357. |
| "Recent Records: 50" | index.html lines 125-148 table `records` | `paginated = filtered[(page-1)*per_page : page*per_page]`, `_per_page()` defaults to `request.args.get("per_page", 50)` clamped 1..200 (routes.py 171-173, 398). It is only the CURRENT PAGE of the table, newest first; page 2 shows the next 50. | LIMIT 50, current view only. |
| "Unique URLs 33" (Statistics Breakdown) | index.html line 161 `visit_frequency.unique_urls` | `freq_stats = analytics_visit_frequency(paginated)` (routes.py 401) -> `visit_frequency_stats()` in app/core/forensics.py line 476: `len(Counter(r.get("url") for r in records))` computed on the PAGINATED slice. | CURRENT PAGE only (the 50 rows), not the full store. |
| "Unique URLs 35" (stat card) | index.html line 89 `summary.stored_stats['urls']` | `stored_stats["urls"] = len(set(all_urls))` where `all_urls` comes from `filtered` (routes.py 425-430). | ACTIVE FILTERED set (357 legacy records -> 35 unique legacy URLs). |
| "3" (dashboard stat card) | varies by card; e.g. `summary.db_stats` cards at index.html 95-99 | `db_stats` is filled by direct SQL counts: `SELECT COUNT(*) FROM evidence` / `evidence_records` and legacy store counts (routes.py 435-477). | FULL database table, independent of filters and pagination. |

In short: `Records` = filtered working set; `Recent Records` = first 50 of that set; `Unique URLs` in the breakdown = distinct URLs inside those 50; `Unique URLs` in the stat row = distinct URLs in the whole filtered set; `DB ...` cards = whole SQLite tables. Different scopes by design; no number is "wrong", but they must not be read as the same quantity.

## 5. Decision requested

I have NOT changed, deleted or restored anything. Please decide whether the 2 test-upload evidence rows, their 1 record and 2 upload files should remain as historical evidence of a click test or be handled otherwise. Any future cleanup must be done by you explicitly; this investigation only reports.

## 6. Verification command used (read-only)

83 baseline hashes re-verified against all files in uploads/: MATCH 83/83, CHANGED 0, MISSING 0, NEW 2.
Legacy store: urls 35, visits 357 (unchanged). Evidence.db: 212/496 (baseline 210/495; +2/+1 as detailed above).
