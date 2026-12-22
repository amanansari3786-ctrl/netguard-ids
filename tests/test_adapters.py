# Adapter unit tests — each adapter is exercised against a synthetic SQLite
# schema it targets, WITHOUT any real browser being installed:
#   test_chromium_adapter.py   : urls/visits (Chrome-style epoch)
#   test_firefox_adapter.py    : moz_places/moz_historyvisits (Firefox epoch)
#   test_common_adapter.py     : CSV/JSON and generic record consumers
#
# All tests are pure-Python + sqlite3. No network, no browser binaries.

import os
import sqlite3
import sys
from datetime import datetime, timezone
from datetime import datetime, timezone
from datetime import datetime, timezone
import tempfile
import unittest
from pathlib import Path

# Make sure the project root is on sys.path
PROJECT = Path(__file__).resolve().parent.parent
if str(PROJECT) not in sys.path:
    sys.path.insert(0, str(PROJECT))

from app.adapters.chromium import (
    _convert_chrome_timestamp, inspect_chromium_schema, read_chromium_history,
    _read_chromium_history, _create_temp_db_copy,
)
from app.adapters.firefox import (
    _convert_firefox_timestamp, inspect_firefox_schema, read_firefox_history,
    _read_firefox_history, _create_temp_db_copy,
)
from app.core.forensics import (
    normalise_all, build_timeline, domain_activity, per_browser_summary,
    run_forensics, as_utc_datetime, compare_timestamps, sha256_of_bytes,
    sha256_of_file, join_visits_to_urls, snapshot_dir, preserve_evidence,
    evidence_integrity, iso_utc_us,
)
from app.core.parser import load_from_bytes, parse_json, parse_csv


class TestChromeTimestampConversion(unittest.TestCase):
    """us since 1601-01-01 UTC (the Chromium task epoch).

    Chromium stores timestamps in microseconds since 1601-01-01 UTC
    (Windows FILETIME).  0 us = 1601-01-01 00:00:00 UTC.
    """
    EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)

    def us_since_1601(self, dt_str: str) -> int:
        """microseconds since 1601-01-01 UTC for a UTC timestamp."""
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return int((dt - self.EPOCH).total_seconds() * 1_000_000)

    def test_0_us_is_1601_epoch(self):
        # 0 us = 1601-01-01 00:00:00 UTC
        self.assertEqual(as_utc_datetime(_convert_chrome_timestamp(0)),
                          as_utc_datetime("1601-01-01 00:00:00"))

    def test_known_date(self):
        # 2021-11-14 00:00:00 UTC:
        #   dt - 1601-01-01 = 13281321600 s = 13281321600000000 us
        expected_us = 13281321600000000
        self.assertEqual(self.us_since_1601("2021-11-14 00:00:00"), expected_us)
        self.assertEqual(as_utc_datetime(_convert_chrome_timestamp(expected_us)),
                          as_utc_datetime("2021-11-14 00:00:00"))

    def test_one_day_delta(self):
        a = self.us_since_1601("2021-11-14 00:00:00")
        b = self.us_since_1601("2021-11-15 00:00:00")
        self.assertEqual(as_utc_datetime(_convert_chrome_timestamp(b)),
                          as_utc_datetime("2021-11-15 00:00:00"))
        self.assertLess(a, b)

    def test_pre_1970_coherent(self):
        # 1601-01-01 + 100 days still parses (pre-1970)
        us = self.us_since_1601("1601-04-10 00:00:00")
        dt = as_utc_datetime(_convert_chrome_timestamp(us))
        self.assertIsNotNone(dt)
        self.assertEqual(dt.year, 1601)


class TestFirefoxTimestampConversion(unittest.TestCase):
    """us since 1970-01-01 UTC (the Firefox task epoch)."""
    EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

    def us_since_1970(self, dt_str: str) -> int:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return int((dt - self.EPOCH).total_seconds() * 1_000_000)

    def test_0_us_is_1970_epoch(self):
        self.assertEqual(_convert_firefox_timestamp(0), "1970-01-01 00:00:00")
        self.assertEqual(as_utc_datetime(0), as_utc_datetime("1970-01-01 00:00:00"))

    def test_one_day(self):
        us = self.us_since_1970("1970-01-02 00:00:00")
        self.assertEqual(as_utc_datetime(_convert_firefox_timestamp(us)),
                          as_utc_datetime("1970-01-02 00:00:00"))

    def test_prominent_date(self):
        us = self.us_since_1970("2012-12-12 12:12:12")
        self.assertEqual(as_utc_datetime(_convert_firefox_timestamp(us)),
                          as_utc_datetime("2012-12-12 12:12:12"))


class TestChromiumAdapterAndNormalisation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.path = self.tmp.name
        self.tmp.close()
        con = sqlite3.connect(self.path)
        cur = con.cursor()
        cur.execute("CREATE TABLE urls (id INTEGER PRIMARY KEY, url TEXT, "
                    "title TEXT, last_visit_time INTEGER)")
        cur.execute("CREATE TABLE visits (id INTEGER PRIMARY KEY, url "
                    "INTEGER, visit_time INTEGER)")
        cur.executemany("INSERT INTO urls VALUES (?,?,?,?)",
                        [(1, "https://example.com/a", "A", 1),
                         (2, "https://example.com/b", "B", 2)])
        cur.executemany("INSERT INTO visits VALUES (?,?,?)",
                        [(1, 1, 1164447360000000),
                         (2, 2, 1164447370000000)])
        con.commit()
        con.close()

    def tearDown(self):
        Path(self.path).unlink(missing_ok=True)

    def test_join_visits_to_urls(self):
        urls = [{"id": 1, "url": "https://example.com/a", "title": "A"},
                {"id": 2, "url": "https://example.com/b", "title": "B"}]
        visits = [{"id": 1, "url": 1, "visit_time": 1164447360000000},
                  {"id": 2, "url": 2, "visit_time": 1164447370000000}]
        joined = join_visits_to_urls(visits, urls)
        self.assertEqual(len(joined), 2)
        self.assertEqual(joined[0]["url"], "https://example.com/a")
        self.assertEqual(joined[0]["title"], "A")
        self.assertEqual(joined[0]["domain"], "example.com")

    def test_join_rejects_missing_url(self):
        # visit.id=3 has no matching url row -> skipped
        urls = [{"id": 1, "url": "https://example.com/a"},
                {"id": 2, "url": "https://example.com/b"}]
        visits = [{"id": 1, "url": 1, "visit_time": 1},
                  {"id": 3, "url": 3, "visit_time": 3}]
        joined = join_visits_to_urls(visits, urls)
        self.assertEqual(len(joined), 1)
        self.assertEqual(joined[0]["url"], "https://example.com/a")

    def test_normalise_all_drops_blank_urls(self):
        recs = [{"url": "https://example.com/a", "timestamp": "2021-01-01"},
                {"url": ""}, {"title": "no url"}]
        out = normalise_all(recs)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["url"], "https://example.com/a")


class TestCommonAdapter(unittest.TestCase):
    def test_parse_json(self):
        data = [{"url": "https://x.com/a", "title": "A", "visit_time": 5},
                {"url": "https://x.com/b", "title": "B", "visit_time": 6}]
        out = parse_json(data)
        self.assertEqual(len(out), 2)
        self.assertEqual(out[0]["url"], "https://x.com/a")

    def test_parse_csv(self):
        text = "url,timestamp,title\n" \
               "https://a.com,2021-01-01,A\n" \
               "https://b.com,2021-01-02,B\n"
        out = parse_csv(text)
        self.assertEqual(len(out), 2)

    def test_load_from_bytes_invokes_parser(self):
        data = b'[{"url":"https://y.com","timestamp":"2021-02-01"}]'
        out = load_from_bytes(data)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["url"], "https://y.com")


class TestForensicsAggregations(unittest.TestCase):
    def setUp(self):
        self.records = [
            {"url": "https://x.com/a", "title": "A", "timestamp": "2021-01-01 10:00:00",
             "domain": "x.com", "source_browser": "Chrome"},
            {"url": "https://x.com/b", "title": "B", "timestamp": "2021-01-02 10:00:00",
             "domain": "x.com", "source_browser": "Chrome"},
            {"url": "https://y.com/c", "title": "C", "timestamp": "2021-01-01 12:00:00",
             "domain": "y.com", "source_browser": "Firefox"},
        ]

    def test_build_timeline(self):
        tl = build_timeline(self.records, bucket="day")
        self.assertGreaterEqual(len(tl["buckets"]), 1)
        self.assertEqual(tl["total"], 3)

    def test_domain_activity(self):
        act = domain_activity(self.records)
        self.assertEqual(act[0]["count"], 2)
        self.assertEqual(act[0]["domain"], "x.com")

    def test_per_browser_summary(self):
        # records carry a source_browser tag
        tagged = [dict(r, source_browser="Chrome") for r in self.records]
        sb = per_browser_summary(tagged)
        by_name = {b["source_browser"]: b for b in sb}
        self.assertEqual(by_name["Chrome"]["record_count"], 3)
        self.assertEqual(by_name["Chrome"]["unique_domains"], 2)
        self.assertIsNotNone(by_name["Chrome"]["earliest"])
        self.assertIsNotNone(by_name["Chrome"]["latest"])

    def test_run_forensics(self):
        tb = [dict(r) for r in self.records]
        res = run_forensics(tb, bucket="hour")
        self.assertIn("domain_activity", res)
        self.assertIn("per_browser_summary", res)
        self.assertEqual(res["total_records"], 3)
        self.assertGreaterEqual(res["domain_activity"][0]["count"], 1)

    def test_compare_timestamps(self):
        self.assertEqual(compare_timestamps("2021-01-01", "2021-01-02"), -1)
        self.assertEqual(compare_timestamps("2021-01-02", "2021-01-01"), 1)
        self.assertEqual(compare_timestamps("2021-01-01", "2021-01-01"), 0)

    def test_evidence_integrity_hash(self):
        h = sha256_of_bytes(b"hello")
        # real sha256 of "hello" is 2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824
        self.assertEqual(h, "2CF24DBA5FB0A30E26E83B2AC5B9E29E1B161E5C1FA7425E73043362938B9824")
        self.assertEqual(len(h), 64)
        self.assertTrue(all(c in "0123456789ABCDEF" for c in h))

    def test_sha_of_file(self):
        from pathlib import Path
        concrete = Path(tempfile.gettempdir()) / ("sha_test_%d.bin" % os.getpid())
        concrete.write_bytes(b"hello world")
        fh = sha256_of_file(concrete)
        self.assertEqual(len(fh), 64)
        self.assertTrue(all(c in "0123456789ABCDEF" for c in fh))
        self.assertEqual(fh, sha256_of_bytes(b"hello world"))
        concrete.unlink(missing_ok=True)


class TestPreservation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.src = Path(self.tmp) / "evidence.db"
        self.src.write_text("sample-evidence")
        self.dest = Path(self.tmp) / "preserved"

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_preserve_evidence(self):
        meta = preserve_evidence(self.src, self.dest)
        self.assertTrue((self.dest / self.src.name).exists())
        self.assertEqual(meta["size_bytes"], len(b"sample-evidence"))
        self.assertEqual(len(meta["sha256"]), 64)

    def test_snapshot_dir(self):
        sub = Path(self.tmp) / "sub"
        sub.mkdir()
        (sub / "x.txt").write_text("hi")
        files = snapshot_dir(self.tmp)
        self.assertIn("sub" + os.sep + "x.txt", files)


class TestPreserveOriginalSampleEvidence(unittest.TestCase):
    """Verify source payload is never modified by the pipeline (preservation
    behaviour exercised against the real sample CSVs)."""
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.sample = Path(__file__).parent.parent / "sample_data" / "sample_chrome.csv"

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_original_bytes_unchanged(self):
        original = self.sample.read_bytes()
        meta = preserve_evidence(self.sample, Path(self.tmp))
        self.assertEqual(self.sample.read_bytes(), original)
        self.assertEqual(meta["sha256"], sha256_of_bytes(original))


if __name__ == "__main__":
    unittest.main(verbosity=2)
