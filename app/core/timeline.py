# Timeline aggregation — groups browsing records by date/time buckets
# so the dashboard can draw a timeline chart.

from datetime import datetime
from collections import Counter


def _parse_timestamp(value):
    """Try to parse a common timestamp string into a datetime."""
    if not value:
        return None
    text = str(value).strip()
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M:%S.%f",
        "%m/%d/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M:%S.%f",
        "%Y-%m-%d",
        "%d-%m-%Y %H:%M:%S",
        "%m/%d/%Y",
        "%d/%m/%Y",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d",
        "%b %d %Y %H:%M:%S",
        "%d %b %Y %H:%M:%S",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _add_hour(dt):
    """Round a datetime down to the hour (floored)."""
    if dt is None:
        return None
    return dt.replace(minute=0, second=0, microsecond=0)


def build_timeline(records, bucket="hour"):
    """
    Return a list of {label, count, sample_urls} sorted by time, plus the
    time-range info needed to draw a timeline axis.
    """
    buckets = {"hour": "hour", "day": "day", "week": "week", "month": "month"}
    key_fn = {
        "hour": lambda d: _add_hour(d),
        "day": lambda d: d.replace(hour=0, minute=0, second=0, microsecond=0),
        "week": lambda d: (d.replace(hour=0, minute=0, second=0, microsecond=0)
                           - __import__("datetime").timedelta(days=d.weekday())),
        "month": lambda d: d.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
    }.get(bucket, lambda d: _add_hour(d))

    counts = Counter()
    valid_keys = set()
    valid_records = []  # Keep actual records to get real min/max timestamps
    for rec in records:
        dt = _parse_timestamp(rec.get("timestamp"))
        if dt is None:
            continue
        key = key_fn(dt)
        if key is None:
            continue
        label = key.strftime("%Y-%m-%d %H:%M") if bucket == "hour" else key.strftime("%Y-%m-%d")
        counts[label] += 1
        valid_keys.add(key)
        valid_records.append((dt, rec))

    if not valid_keys:
        return [], {"start": None, "end": None, "total": 0}

    sorted_keys = sorted(valid_keys)
    # Build a small sample of up to 3 URLs per bucket for the timeline table
    # so the user can see which sites fired during that time window.
    sample_urls = {}
    for dt, rec in valid_records:
        key = key_fn(dt)
        if key not in sample_urls:
            sample_urls[key] = []
        url = rec.get("url") or ""
        if url and url not in sample_urls[key]:
            sample_urls[key].append(url)
        if len(sample_urls[key]) >= 3:
            continue

    timeline = []
    for k in sorted_keys:
        label = k.strftime("%Y-%m-%d %H:%M") if bucket == "hour" else k.strftime("%Y-%m-%d")
        key = key_fn(k)
        urls = ", ".join(sample_urls.get(key, []))
        timeline.append({"label": label, "count": counts[label], "sample_urls": urls.split(", ")})

    # Get the actual first and last record timestamps
    actual_start_dt = min(dt for dt, _ in valid_records)
    actual_end_dt = max(dt for dt, _ in valid_records)

    return timeline, {
        "start": actual_start_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "end": actual_end_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "total": len(valid_records),
    }


def top_domains(records, limit=10):
    """Return the most visited domains with visit counts."""
    c = Counter()
    for rec in records:
        domain = rec.get("domain") or ""
        if not domain:
            domain = "(no domain)"
        c[domain] += 1
    return [{"domain": d, "count": n} for d, n in c.most_common(limit)]


def top_titles(records, limit=10):
    """Return the most visited page titles with visit counts."""
    c = Counter()
    for rec in records:
        title = rec.get("title") or "(untitled)"
        c[title] += 1
    return [{"title": t, "count": n} for t, n in c.most_common(limit)]


def record_count(records):
    return len(records)
