# CSV & PDF report export.
# CSV export writes a clean table; PDF export uses reportlab to build a
# simple, printable forensic timeline report.

import io
import csv
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from .timeline import record_count, build_timeline

# Fixed column headers for the exported CSV.
FIELD_NAMES = [
    "ID",
    "Date & Time",
    "URL",
    "Domain",
    "Title",
    "Visit Count",
]


def _ensure_dir(path):
    """Create parent directories if they don't exist. Returns the path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _normalize_record(rec):
    """Fill in missing domain (from URL) and visit_count (default 1)."""
    url = rec.get("url", "") or ""
    domain = rec.get("domain") or ""
    if not domain and url:
        # crude domain extraction from URL
        import re
        m = re.search(r"https?://([^/]+)", url)
        domain = m.group(1) if m else ""
    return {
        "timestamp": rec.get("timestamp") or "",
        "url": url,
        "domain": domain,
        "title": rec.get("title") or "",
        "visit_count": rec.get("visit_count", 1),
    }


def _write_csv(records, filepath):
    """Write records to a CSV file (creates parent dirs as needed)."""
    path = _ensure_dir(filepath)
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(FIELD_NAMES)
        for idx, rec in enumerate(records, start=1):
            n = _normalize_record(rec)
            writer.writerow([
                idx,
                n["timestamp"],
                n["url"],
                n["domain"],
                n["title"],
                n["visit_count"],
            ])
    return path


def export_csv(records, filepath):
    """Write records to a CSV file and return the path written."""
    path = _write_csv(records, filepath)
    return path


def _build_pdf(records, timeline_info, outbuffer):
    doc = SimpleDocTemplate(
        outbuffer,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="Browser History Forensics Report",
    )
    styles = getSampleStyleSheet()
    cell_style = ParagraphStyle(
        "cell", parent=styles["BodyText"], fontSize=7, leading=9,
        wordWrap="CUT",  # long URLs break inside the cell instead of overflowing
    )
    head_style = ParagraphStyle(
        "cellhead", parent=cell_style, fontName="Helvetica-Bold",
        textColor=colors.white,
    )
    from xml.sax.saxutils import escape

    def cell(value):
        return Paragraph(escape(str(value)), cell_style)

    story = []
    story.append(Paragraph("Browser History Forensics Report", styles["Title"]))
    story.append(Spacer(1, 6 * mm))

    meta = [
        ["Generated on", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
        ["Total records", str(record_count(records))],
        ["Time range", f"{timeline_info.get('start', 'N/A')} to {timeline_info.get('end', 'N/A')}"],
        ["Timeline bucket", timeline_info.get("bucket", "hour")],
    ]
    meta_table = Table(meta, colWidths=[50 * mm, 100 * mm])
    meta_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("Timeline Overview", styles["Heading2"]))
    if timeline_info.get("total") == 0:
        story.append(Paragraph("No timestamped records found in the dataset.", styles["Normal"]))
    else:
        tl = timeline_info["timeline"]
        table_data = [["Time Bucket", "Record Count", "% of Total"]]
        for entry in tl:
            pct = 100.0 * entry["count"] / timeline_info["total"]
            table_data.append([
                entry["label"],
                str(entry["count"]),
                f"{pct:.1f}%",
            ])
        tb = Table(table_data, colWidths=[55 * mm, 40 * mm, 40 * mm])
        tb.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#444444")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.whitesmoke]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ]))
        story.append(tb)

    story.append(PageBreak())
    story.append(Paragraph("Full Records (Chronological)", styles["Heading2"]))

    records_sorted = sorted(records, key=lambda r: r.get("timestamp", ""))
    table_data = [[Paragraph(escape(x), head_style)
                   for x in ["#", "Date & Time", "URL", "Domain", "Title", "Visits"]]]
    for idx, rec in enumerate(records_sorted, start=1):
        n = _normalize_record(rec)
        table_data.append([
            cell(idx), cell(n["timestamp"]), cell(n["url"]),
            cell(n["domain"]), cell(n["title"]), cell(n["visit_count"]),
        ])

    tbl = Table(table_data, colWidths=[10 * mm, 35 * mm, 50 * mm, 35 * mm, 40 * mm, 15 * mm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#444444")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.whitesmoke]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tbl)

    doc.build(story)
    return outbuffer


def export_pdf(records, filepath, bucket="hour"):
    """
    Build a PDF report and write it to `filepath`.
    Returns the absolute path written.
    """
    timeline_info = {
        "timeline": [],
        "start": "N/A",
        "end": "N/A",
        "bucket": bucket,
        "total": record_count(records),
    }
    if records:
        timeline, rng = build_timeline(records, bucket)
        timeline_info["timeline"] = timeline
        timeline_info["start"] = rng["start"]
        timeline_info["end"] = rng["end"]

    buffer = io.BytesIO()
    _build_pdf(records, timeline_info, buffer)
    buffer.seek(0)
    path = _ensure_dir(filepath)
    with open(path, "wb") as fh:
        fh.write(buffer.getvalue())
    return path
