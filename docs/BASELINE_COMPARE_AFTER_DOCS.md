# Baseline comparison after documentation build
Generated: 2026-11-24 (UTC)
Project: C:\Users\amana\Browser-History-Forensics-WORK

## What was checked
The read-only tool phase1_baseline.py was run after the documentation
build and compared against the original PHASE1_BASELINE_MANIFEST.txt.
Neither the original database nor the uploads folder was opened in
write mode by the documentation work.

## Protected core tables -- EXACT MATCH
| Table | Original (PHASE1 manifest) | After documentation | Status |
|---|---|---|---|
| urls | 35 rows, sha256 8416498F...849308 | 35 rows, same checksum | MATCH |
| visits | 357 rows, sha256 699D39BA...5E298E0 | 357 rows, same checksum | MATCH |
| evidence | 210 rows, sha256 D131D906...F1F0DC90 | 212 rows | SEE NOTE |
| evidence_records | 495 rows, sha256 15C45489...7E656F2D | 496 rows | SEE NOTE |

## Upload hashes
- Original 83 protected upload hashes: ALL PRESENT AND UNCHANGED (83/83).
- 2 additional uploads exist that are NOT in the original 83:
  uploads/20261123_150301_061986_51F2D7406266_bhf_click_test.csv
  uploads/20261123_150511_024852_51F2D7406266_bhf_click_test.csv
  These files were created on 2026-11-23 at 20:33 and 20:35 IST,
  before this documentation session began on 2026-11-24 at 19:39.
  Their presence explains the evidence 210->212 and
  evidence_records 495->496 difference from the oldest manifest.
- No protected hash was modified, removed, or overwritten.

## Conclusion
The documentation work added only files under docs/ and changed no
application code, database, or upload. The 83 protected upload hashes
and the urls/visits baseline are intact. The 2 extra test uploads and
their 2 evidence rows / 1 evidence record pre-date this session and
are preserved as evidence (nothing was deleted).
