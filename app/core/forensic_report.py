"""Phase 7: professional forensic PDF report (case, evidence, hashes,
findings, methodology, limitations, conclusion) + CSV/JSON export.
Reads real DB facts only; AI summary is clearly labelled and optional.
"""
from __future__ import annotations

import csv
import io
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from app.core.paths import evidence_db_path


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(evidence_db_path()))
    conn.row_factory = sqlite3.Row
    return conn


def _safe_rows(conn, sql, params=()) -> list[dict]:
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    except sqlite3.Error:
        return []


def gather(case_id: str | None = None) -> dict[str, Any]:
    conn = _connect()
    try:
        case = None
        if case_id:
            case = _safe_rows(conn, "SELECT * FROM cases WHERE case_id=?", (case_id,))
            case = case[0] if case else None
        evidence = _safe_rows(
            conn,
            "SELECT e.* FROM evidence e JOIN case_evidence ce ON ce.evidence_id=e.id "
            "WHERE ce.case_id=? ORDER BY ce.linked_at" if case_id else
            "SELECT * FROM evidence ORDER BY created_at DESC LIMIT 50",
            (case_id,) if case_id else (),
        )
        total_records = conn.execute("SELECT COUNT(*) FROM evidence_records").fetchone()[0]
        timeline = _safe_rows(
            conn,
            "SELECT timestamp,url,title,domain FROM evidence_records "
            "ORDER BY timestamp ASC LIMIT 80",
        )
        threats = _safe_rows(conn, "SELECT * FROM threat_findings ORDER BY risk_score DESC LIMIT 30")
        ips = _safe_rows(conn, "SELECT ip,country,note FROM ip_findings ORDER BY ip LIMIT 30")
        custody = _safe_rows(conn, "SELECT * FROM custody_log ORDER BY id DESC LIMIT 40")
        ai = _safe_rows(conn, "SELECT question,response,status FROM ai_interactions ORDER BY id DESC LIMIT 1")
    finally:
        conn.close()
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "case": case,
        "evidence": evidence,
        "total_records": total_records,
        "timeline": timeline,
        "threats": threats,
        "ips": ips,
        "custody": custody,
        "ai_summary": ai[0] if ai else None,
    }


def build_pdf(data: dict[str, Any]) -> bytes:
    styles = getSampleStyleSheet()
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9,
                          leading=12, alignment=TA_LEFT, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=colors.HexColor("#1e3a5f"))
    title = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#0f172a"))
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Forensic Investigation Report")
    S = []

    from xml.sax.saxutils import escape
    cell_style = ParagraphStyle("cell", parent=body, fontSize=7, leading=9,
                                wordWrap="CUT")
    head_style = ParagraphStyle("cellhead", parent=cell_style,
                                textColor=colors.white, fontName="Helvetica-Bold")

    def table(headers, rows, widths=None):
        wrapped = [[Paragraph(escape(str(h)), head_style) for h in headers]]
        wrapped += [[Paragraph(escape(str(v)), cell_style) for v in row] for row in rows]
        t = Table(wrapped, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ]))
        return t

    S.append(Paragraph("Digital Forensic Investigation Report", title))
    S.append(Paragraph(f"Generated (UTC): {data['generated_at']}", body))
    case = data["case"]
    S.append(Paragraph("1. Case Information", h2))
    S.append(Paragraph(
        f"Case ID: {case['case_id'] if case else 'Not assigned'}<br/>"
        f"Title: {case.get('title', '') if case else 'N/A'}<br/>"
        f"Status: {case.get('status', '') if case else 'N/A'}<br/>"
        f"Investigator: {case.get('investigator', '') if case else 'N/A'}<br/>"
        f"Notes: {(case.get('notes', '') if case else '')[:600]}", body))

    S.append(Paragraph("2. Evidence Inventory &amp; Integrity", h2))
    rows = [[str(e.get("id", ""))[:12], str(e.get("original_name", ""))[:40],
             str(e.get("browser_name", ""))[:18], str(e.get("total_records", "")),
             str(e.get("sha256", ""))[:24]] for e in data["evidence"]]
    S.append(table(["ID", "Original", "Browser", "Records", "SHA-256"], rows,
                   [24 * mm, 45 * mm, 28 * mm, 18 * mm, 50 * mm]))
    S.append(Paragraph("Original evidence files are preserved unchanged; hashes above are computed at import. "
                       "Integrity can be reverified against the preserved files.", body))

    S.append(Paragraph("3. Browser Activity Timeline (first 80 records)", h2))
    rows = [[str(r.get("timestamp", ""))[:19], str(r.get("domain", ""))[:30],
             str(r.get("title", ""))[:40]] for r in data["timeline"]]
    S.append(table(["Timestamp (UTC)", "Domain", "Title"], rows,
                   [36 * mm, 45 * mm, 84 * mm]))

    S.append(PageBreak())
    S.append(Paragraph("4. Suspicious URL Findings", h2))
    rows = [[str(f.get("indicator", ""))[:45], str(f.get("source", "")),
             str(f.get("risk_score", "")), str(f.get("verdict", "")),
             "; ".join(f.get("reasons", []))[:80]] for f in data["threats"]]
    S.append(table(["Indicator", "Source", "Risk", "Verdict", "Reasons"], rows,
                   [40 * mm, 24 * mm, 12 * mm, 20 * mm, 69 * mm]))
    S.append(Paragraph("Heuristic results are observations, not proof of malicious intent. No URL was visited automatically.", body))

    S.append(Paragraph("5. IP Intelligence", h2))
    rows = [[str(i.get("ip", "")), str(i.get("country", "") or "—"),
             str(i.get("note", ""))[:100]] for i in data["ips"]]
    S.append(table(["IP (from evidence)", "Country (external)", "Note"], rows,
                   [32 * mm, 30 * mm, 103 * mm]))
    S.append(Paragraph("Browser history does not normally contain the visitor's public IP. "
                       "No IP or location is inferred for the user.", body))

    S.append(Paragraph("6. Chain of Custody (recent)", h2))
    rows = [[str(c.get("timestamp", ""))[:19], str(c.get("action", "")),
             str(c.get("actor", "")), str(c.get("detail", ""))[:80]] for c in data["custody"]]
    S.append(table(["Time", "Action", "Actor", "Detail"], rows,
                   [36 * mm, 30 * mm, 24 * mm, 75 * mm]))

    S.append(Paragraph("7. Investigation Methodology", h2))
    S.append(Paragraph(
        "Evidence was preserved byte-for-byte on import and hashed with SHA-256. "
        "Browser history (Chromium/Firefox or CSV/JSON export) was parsed read-only, "
        "timestamps normalised to UTC and records linked to the evidence item. "
        "Analysis comprises chronological ordering, domain frequency, duplicate fingerprinting, "
        "and offline URL heuristics. External reputation geolocation lookups are opt-in only.", body))

    S.append(Paragraph("8. AI-Generated Summary (unverified — label)", h2))
    ai = data["ai_summary"]
    S.append(Paragraph(
        (str(ai.get("response", ""))[:1200] if ai else "No AI interaction recorded (assistant OFF or unused)."), body))
    S.append(Paragraph("The text above is AI-generated, must be treated as unverified, and cannot replace "
                       "evidence-based conclusions.", body))

    S.append(Paragraph("9. Limitations", h2))
    S.append(Paragraph(
        "Browser history shows visits recorded by the browser on the examined device; it is not a complete "
        "record of all user activity and can be deleted or altered before acquisition. Deleted visits, "
        "incognito/private sessions and other devices are not represented. Domain reputation is heuristic "
        "unless an external provider was explicitly queried. No conclusion about a person's identity or "
        "exact location can be drawn from this data alone.", body))

    S.append(Paragraph("10. Conclusion &amp; Integrity Status", h2))
    S.append(Paragraph(
        f"Report covers {len(data['evidence'])} evidence item(s) and {data['total_records']} stored records "
        "in the database. Findings above are limited to the preserved evidence examined. "
        "Original evidence files remain unchanged; verify integrity by comparing SHA-256 hashes with the "
        "preserved copies.", body))

    doc.build(S)
    return out.getvalue()


def export_json(data: dict[str, Any]) -> bytes:
    return json.dumps(data, indent=2, ensure_ascii=False, default=str).encode("utf-8")


def export_csv(data: dict[str, Any]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["timestamp", "domain", "title", "url"])
    for r in data["timeline"]:
        w.writerow([r.get("timestamp", ""), r.get("domain", ""),
                    r.get("title", ""), r.get("url", "")])
    return buf.getvalue().encode("utf-8-sig")
