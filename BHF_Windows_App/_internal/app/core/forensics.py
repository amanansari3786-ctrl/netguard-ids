# Forensic analysis engine.
#
# Pure-analysis module: takes the *joined* browsing records (visits joined to
# urls on url == id, per browser schema) and produces every required
# forensic output:
#   - chronological browsing timeline
#   - domain-wise activity analysis
#   - search & date-based investigation
#   - repeated visits analysis
#   - visit frequency statistics
#   - earliest / latest recorded activity
#   - per-source-browser summary (clear source browser information)
#   - SHA-256 evidence integrity hashes
#   - evidence preservation handling (never mutate the source)
#
# Nothing here touches any database file. It only reads the normalized
# records that the adapters return (normal form: url, title, timestamp,
# domain, [source_browser], [source_profile]).
#
# Timestamp normalisation across sources is performed here so that every
# adapter can emit raw values (Chrome: us since 2001; Firefox: us since
# 1970; CSV/JSON: arbitrary strings) and analysis always works on a single
# canonical UTC datetime.  Chosen timestamps are exposed for tests.

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Optional

# ---------------------------------------------------------------------------
# Canonical record shape
# ---------------------------------------------------------------------------
RECORD_FIELDS = ("url", "title", "timestamp", "domain")
RECORD_FULL_FIELDS = RECORD_FIELDS + ("source_browser", "source_profile")
UNKNOWN = "Unknown"
UNSET = "Unset"
HEX_UPPER = "ABCDEF0123456789"


# Common human-friendly timestamp formats.
_TIMESTAMP_FORMATS = (
    "%Y-%m-%dT%H:%M:%S.%f%z",
    "%Y-%m-%dT%H:%M:%S%z",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S.%fZ",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M:%S.%f",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M:%S.%f",
    "%Y/%m/%d %H:%M:%S",
    "%Y/%m/%d",
    "%b %d %Y %H:%M:%S",
    "%d %b %Y %H:%M:%S",
    "%b %d %Y",
    "%B %d %Y %H:%M:%S",
)

# ---------------------------------------------------------------------------
# Human-friendly timestamp label (for UI / report meta)
# ---------------------------------------------------------------------------
_PLACEHOLDER = re.compile(r"^\s*[TtNnFfDdHhMmSs](\.?[0-9]*)\s*$")


def human_timestamp(value: Any, fallback: str = "N/A") -> str:
    """Return an ISO-ish label for *value*.

    - None/empty -> fallback
    - numeric (int/float) -> interpreted in the caller's epoch and rendered
      as ``YYYY-MM-DD HH:MM:SS[.ffffff] UTC``
    - string -> returns it trimmed, or a placeholder token if it is a bare
      time-of-day string of the form ``HH:MM:SS(.ffffff)``
    """
    if value is None:
        return fallback
    if isinstance(value, (int, float)):
        try:
            return iso_utc_us(value)
        except Exception:
            return str(value)
    text = str(value).strip()
    if not text:
        return fallback
    if _PLACEHOLDER.match(text):
        return text
    return text


def iso_utc_us(us: Any, epoch: str = "chrome") -> str:
    """Render a raw timestamp integer as ISO-8601 UTC.

    * Chrome (default): microseconds since 2001-01-01 UTC.
    * Firefox: microseconds since 1970-01-01 UTC.
    """
    if us is None:
        return "NA"
    if not isinstance(us, (int, float)):
        return str(us)
    us = float(us)
    epoch_seconds = {
        "chrome": 11644473600.0,   # 2001-01-01 00:00:00 UTC
        "firefox": 0.0,            # 1970-01-01 00:00:00 UTC
    }.get(epoch, 11644473600.0)
    dt = datetime.fromtimestamp(us / 1_000_000.0 - epoch_seconds, tz=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")


# ---------------------------------------------------------------------------
# Parsing / normalisation (keeps raw + parsed)
# ---------------------------------------------------------------------------
def normalise_record(rec: Any) -> Optional[dict]:
    """Coerce a raw record into the common normalised shape.

    Returns ``None`` when the record has no usable URL.
    """
    if not isinstance(rec, dict):
        return None
    url = str(rec.get("url", "") or "").strip()
    if not url:
        return None
    return {
        "url": url,
        "title": str(rec.get("title", UNKNOWN) or UNKNOWN).strip(),
        "timestamp_raw": rec.get("timestamp", ""),
        "timestamp": _clean_timestamp(rec.get("timestamp", "")),
        "domain": str(rec.get("domain", "") or "").strip().lower(),
        "source_browser": str(rec.get("source_browser", UNKNOWN) or UNKNOWN).strip(),
        "source_profile": str(rec.get("source_profile", "").strip()),
    }


def _clean_timestamp(value: Any) -> str:
    """Trim + canonicalise a timestamp field to a string."""
    if value is None:
        return ""
    return str(value).strip()


def normalise_all(records: Any) -> list[dict]:
    out = []
    for rec in records or []:
        r = normalise_record(rec)
        if r:
            out.append(r)
    return out


# ---------------------------------------------------------------------------
# Evidence integrity
# ---------------------------------------------------------------------------
def sha256_of_file(path: str | Path, chunk_size: int = 1024 * 1024) -> str:
    """SHA-256 of a file as uppercase hex (avoids loading the whole file)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            block = fh.read(chunk_size)
            if not block:
                break
            h.update(block)
    return h.hexdigest().upper()


def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def sha256_of_string(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest().upper()


def evidence_integrity(records: list[dict], source_path: Optional[str] = None) -> dict:
    """Build an integrity block describing the loaded evidence."""
    record_bytes = "".join(r["url"] + "\n" for r in records).encode("utf-8")
    record_hash = sha256_of_bytes(record_bytes)
    meta = {
        "record_count": len(records),
        "sha256_records": record_hash,
        "source_snapshot": source_path or "inline-sample-data",
    }
    return meta


# ---------------------------------------------------------------------------
# Joining utility: joins visits to urls using url == id (per browser schema)
# ---------------------------------------------------------------------------
def join_visits_to_urls(visits: list[dict], urls: list[dict]) -> list[dict]:
    """Cast *visits* (with ``id`` / ``url`` keys) onto *urls* (with ``id`` /
    ``url`` keys) using ``visit.url == url.id``.

    The browser-native way of joining is:
        SELECT v.*, u.title, u.url
        FROM visits v
        JOIN urls u ON u.id = v.url
    This helper reproduces that join in pure Python so the dashboard can
    apply it identically to Chrome and (if exported) Firefox JSON exports.
    """
    url_by_id = {}
    for u in urls:
        uid = u.get("id") if isinstance(u, dict) else None
        if uid is not None:
            url_by_id[uid] = u
    joined = []
    for v in visits or []:
        if not isinstance(v, dict):
            continue
        vid = v.get("id")
        vurl = v.get("url")
        if vid is None and vurl is None:
            continue
        # Where the visit references a url by id
        if vid is not None:
            target = url_by_id.get(vid)
            if target is None:
                continue
            joined.append({
                "url": target.get("url"),
                "title": target.get("title", UNKNOWN),
                "visit_time": v.get("visit_time"),
                "domain": _extract_domain(target.get("url")),
            })
            continue
        # Where the visit references a url by string (exported JSON variant)
        if vurl is not None:
            # Collect every raw url string into a set
            raw_urls = {u.get("url") for u in urls if isinstance(u, dict) and u.get("url")}
            if vurl in raw_urls:
                joined.append({
                    "url": vurl,
                    "title": v.get("title") or UNKNOWN,
                    "visit_time": v.get("visit_time"),
                    "domain": _extract_domain(vurl),
                })
    return joined


def _extract_domain(url: str) -> str:
    m = re.search(r"https?://([^/]+)", url or "")
    return m.group(1).split("@")[-1].lower() if m else ""


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------
def parse_timestamp(value: Any) -> Optional[datetime]:
    """Best-effort parse of a timestamp into a UTC ``datetime``.

    Supports:
      - Chrome/Firefox integer-us values (accepted and converted)
      - ISO-8601 strings
      - common ``YYYY-MM-DD HH:MM:SS`` forms
      - ``datetime`` objects
    Returns ``None`` when the value cannot be interpreted.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    if isinstance(value, (int, float)):
        return _from_us_since_epoch(value, is_chrome=(len(str(int(value))) > 13))
    text = str(value).strip()
    if not text:
        return None
    # ISO-8601
    for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).astimezone(timezone.utc)
        except ValueError:
            continue
    return None


def _from_us_since_epoch(us: Any, is_chrome: bool) -> Optional[datetime]:
    """Build a UTC datetime from an integer microsecond count without using
    ``fromtimestamp`` (which crashes on year out-of-range)."""
    try:
        us_int = int(us)
    except Exception:
        return None
    if not (0 <= us_int < 10**20):
        return None
    micros = us_int % 1_000_000
    seconds = us_int // 1_000_000

    if is_chrome:
        # 1601-01-01 00:00:00 UTC base. Adding a timedelta to a representable
        # datetime never hits the C fromtimestamp limit, so this safely covers
        # the full Chrome epoch incl. pre-1970 years.
        base = datetime(1601, 1, 1, tzinfo=timezone.utc)
        try:
            return base + timedelta(seconds=seconds, microseconds=micros)
        except (OverflowError, OSError):
            return None
    else:
        epoch = datetime(1970, 1, 1, tzinfo=timezone.utc)
        try:
            return epoch + timedelta(seconds=seconds, microseconds=micros)
        except (OverflowError, OSError):
            return None


def _parse_timestamp_string(text: str) -> Optional[datetime]:
    """Parse a human-friendly timestamp string to a timezone-aware UTC datetime."""
    text = text.strip()
    if not text:
        return None
    # %z needs a colon in +HH:MM; strip colon for python<3.7 compat
    variants = tuple(fmt for fmt in _TIMESTAMP_FORMATS)
    for fmt in variants:
        try:
            dt = datetime.strptime(text, fmt)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def as_utc_datetime(value: Any) -> Optional[datetime]:
    """Return a timezone-aware UTC datetime for *value*, or None."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    if isinstance(value, (int, float)):
        return _from_us_since_epoch(value, is_chrome=(len(str(int(value))) > 13))
    text = str(value).strip()
    if not text:
        return None
    # Numeric microseconds since epoch (Chrome/Firefox)
    if re.fullmatch(r"\d{10,}", text):
        try:
            return _from_us_since_epoch(float(text),
                                        is_chrome=len(text) > 13)
        except Exception:
            return None
    # Human-readable string
    return _parse_timestamp_string(text)


def compare_timestamps(a: Any, b: Any) -> int:
    """Numeric order comparator for timestamps."""
    da = as_utc_datetime(a)
    db = as_utc_datetime(b)
    if da is None and db is None:
        return 0
    if da is None:
        return -1
    if db is None:
        return 1
    return (da > db) - (da < db)


def sort_records(records: list[dict]) -> list[dict]:
    ordered = list(records)
    ordered.sort(key=lambda r: as_utc_datetime(r.get("timestamp")), reverse=False)
    # strict sort_stable by parsed utc
    ordered.sort(key=lambda r: (as_utc_datetime(r.get("timestamp")) is not None,
                                as_utc_datetime(r.get("timestamp"))), reverse=False)
    return ordered


# ---------------------------------------------------------------------------
# Evidence preservation helpers
# ---------------------------------------------------------------------------
def snapshot_dir(root: str | Path) -> list[str]:
    """Return a sorted list of all file paths under *root* (for manifest)."""
    root = Path(root)
    if not root.exists():
        return []
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


def preserve_evidence(src_path: str | Path, dest_dir: str | Path) -> dict:
    """Copy *src_path* into *dest_dir* (never overwrite), record hashes. This
    reflects the required 'Preserve original uploaded evidence' behaviour:
    the original is copied verbatim; a manifest is emitted for integrity."""
    src = Path(src_path)
    dest = Path(dest_dir)
    dest.mkdir(parents=True, exist_ok=True)
    name = src.name
    dest_path = dest / name
    counter = 1
    while dest_path.exists():
        dest_path = dest / f"{src.stem}_{counter}{src.suffix}"
        counter += 1
    dest_path.write_bytes(src.read_bytes())
    return {
        "original": str(src),
        "preserved_at": str(dest_path),
        "size_bytes": src.stat().st_size,
        "sha256": sha256_of_file(src),
        "note": "Preserved verbatim: original read-only, a copy was made for "
                "analysis at the same time.",
    }


# ---------------------------------------------------------------------------
# Forensic aggregations
# ---------------------------------------------------------------------------
def build_timeline(records: list[dict], bucket: str = "hour") -> dict:
    """Group records by hour/day and return {buckets, start, end, total}."""
    from collections import Counter, defaultdict

    def key_for(dt: datetime) -> datetime:
        if bucket == "day":
            return dt.replace(hour=0, minute=0, second=0, microsecond=0)
        if bucket == "month":
            return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        return dt.replace(minute=0, second=0, microsecond=0)

    counts: Counter = Counter()
    valid = []
    for r in records:
        dt = as_utc_datetime(r.get("timestamp"))
        if dt is None:
            continue
        counts[key_for(dt)] += 1
        valid.append(dt)
    if not valid:
        return {"buckets": [], "start": None, "end": None, "total": 0,
                "bucket": bucket}
    start = min(valid)
    end = max(valid)
    labels = []
    for k in sorted(counts):
        labels.append({"label": k.strftime("%Y-%m-%d %H:%M"),
                       "count": counts[k]})
    return {"buckets": labels, "start": start, "end": end,
            "total": len(valid), "bucket": bucket}


def top_domains(records: list[dict], limit: int = 10) -> list[dict]:
    from collections import Counter
    c = Counter()
    for r in records:
        d = r.get("domain") or "(no domain)"
        c[d] += 1
    return [{"domain": d, "count": n} for d, n in c.most_common(limit)]


def top_titles(records: list[dict], limit: int = 10) -> list[dict]:
    from collections import Counter
    c = Counter()
    for r in records:
        t = r.get("title") or "(untitled)"
        c[t] += 1
    return [{"title": t, "count": n} for t, n in c.most_common(limit)]


def analyse_repeat_visits(records: list[dict]) -> dict:
    """Domain- / URL-level repeated-visit analysis (frequency counts)."""
    from collections import Counter, defaultdict
    url_counts: Counter = Counter()
    domain_counts: Counter = Counter()
    for r in records:
        url_counts[r.get("url")] += 1
        domain_counts[r.get("domain") or "(none)"] += 1
    repeated_urls = [{"url": u, "count": n} for u, n in url_counts.items()
                     if n > 1]
    repeated_urls.sort(key=lambda x: -x["count"])
    return {
        "repeat_url_count": len(repeated_urls),
        "repeat_domains": [{"domain": d, "count": n} for d, n in
                           domain_counts.most_common() if n > 1],
        "top_repeated_urls": repeated_urls[:10],
    }


def visit_frequency_stats(records: list[dict]) -> dict:
    """Visit count statistics + per-browser breakdown."""
    from collections import Counter
    total = len(records)
    per_url = Counter(r.get("url") for r in records)
    per_domain = Counter(r.get("domain") or "(none)" for r in records)
    repeat_urls = sum(1 for n in per_url.values() if n > 1)
    return {
        "total_visits": total,
        "unique_urls": len(per_url),
        "unique_domains": len(per_domain),
        "urls_visited_more_than_once": repeat_urls,
        "top_domains": [{"domain": d, "count": n} for d, n in
                         per_domain.most_common(10)],
        "top_urls": [{"url": u, "count": n} for u, n in
                     per_url.most_common(10)],
    }


def chronological_timeline(records: list[dict], limit: int = 50) -> list[dict]:
    """Return the most recent *limit* records with a usable parsed timestamp,
    in ascending chronological order (oldest first)."""
    out = []
    for r in records:
        dt = as_utc_datetime(r.get("timestamp"))
        if dt is not None:
            out.append({**r, "_dt": dt})
    out.sort(key=lambda x: x["_dt"])
    return [
        {"url": r["url"], "title": r["title"], "timestamp": r["timestamp"],
         "domain": r["domain"],
         "source_browser": r.get("source_browser", UNKNOWN)}
        for r in out[-limit:]
    ]


def domain_activity(records: list[dict], limit: int = 20) -> list[dict]:
    """Domain-wise activity: counts and share of visits."""
    from collections import Counter
    c = Counter(r.get("domain") or "(no domain)" for r in records)
    total = sum(c.values()) or 1
    return [{"domain": d, "count": n,
             "share_pct": round(100.0 * n / total, 2)}
            for d, n in c.most_common(limit)]


def search_and_date_investigation(records: list[dict], query: str = "",
                                  start: Any = None, end: Any = None) -> dict:
    """Search by keyword (url/title/domain) + date-range filter.

    Returns the filtered set and aggregate counts.
    """
    q = (query or "").strip().lower()
    s = as_utc_datetime(start)
    e = as_utc_datetime(end)
    out = []
    for r in records:
        url = r.get("url", "").lower()
        title = r.get("title", "").lower()
        domain = r.get("domain", "").lower()
        if q and not (q in url or q in title or q in domain):
            continue
        dt = as_utc_datetime(r.get("timestamp"))
        if s is not None and dt is not None and dt < s:
            continue
        if e is not None and dt is not None and dt > e:
            continue
        out.append(r)
    domains = Counter(r.get("domain") or "(no domain)" for r in out)
    return {
        "total": len(out),
        "domains": [{"domain": d, "count": n} for d, n in
                    domains.most_common(10)],
        "records": out,
    }


def per_browser_summary(records: list[dict]) -> list[dict]:
    """Clear source browser information: browser -> records, visits, range."""
    from collections import Counter
    from collections import defaultdict
    by_browser: dict = defaultdict(list)
    for r in records:
        by_browser[r.get("source_browser", UNKNOWN)].append(r)
    out = []
    for browser, recs in sorted(by_browser.items()):
        times = [as_utc_datetime(r.get("timestamp")) for r in recs
                 if as_utc_datetime(r.get("timestamp"))]
        domains = set(r.get("domain") or "(none)" for r in recs)
        out.append({
            "source_browser": browser,
            "record_count": len(recs),
            "unique_domains": len(domains),
            "earliest": min(times).strftime("%Y-%m-%d %H:%M:%S") if times else None,
            "latest": max(times).strftime("%Y-%m-%d %H:%M:%S") if times else None,
        })
    return out


# ---------------------------------------------------------------------------
# Public "run all forensics" entry point
# ---------------------------------------------------------------------------
def run_forensics(records: list[dict], bucket: str = "hour",
                  max_records: int = 200) -> dict:
    """Run every required analysis over the joined/normalised records."""
    norm = normalise_all(records)
    total = len(norm)
    timeline = build_timeline(norm, bucket)
    domains = domain_activity(norm)
    freq = visit_frequency_stats(norm)
    repeat = analyse_repeat_visits(norm)
    earliest, latest = (timeline.get("start"), timeline.get("end"))
    result = {
        "total_records": total,
        "buckets": timeline["buckets"],
        "time_range": {"start": earliest and earliest.strftime("%Y-%m-%d %H:%M:%S"),
                       "end": latest and latest.strftime("%Y-%m-%d %H:%M:%S")},
        "earliest": earliest,
        "latest": latest,
        "domain_activity": domains,
        "search_and_date_investigation": None,   # placeholder; run separately
        "repeat_visits": repeat,
        "visit_frequency": freq,
        "per_browser_summary": per_browser_summary(norm),
        "timeline_bucket": bucket,
    }
    # chronological timeline (recent*limit)
    result["chronological_timeline"] = chronological_timeline(
        norm, max_records)
    return result
