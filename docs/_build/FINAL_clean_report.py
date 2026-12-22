# -*- coding: utf-8 -*-
"""FINAL clean report build - no timeline shot, 9 clean screenshots, verified facts only."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
DOCS=ROOT/"docs"; FIG=DOCS/"figures"; SC=FIG/"screens"
OUT=DOCS/"Project_Report.docx"
NAVY=RGBColor(31,53,100); TEAL=RGBColor(0,140,166); GREY=RGBColor(90,100,115)
d=Document()
for s in d.sections:
    s.page_width=Mm(210); s.page_height=Mm(297)
    s.top_margin=Inches(1); s.bottom_margin=Inches(1)
    s.left_margin=Inches(1); s.right_margin=Inches(1)
st=d.styles["Normal"]; st.font.name="Times New Roman"; st.font.size=Pt(12)
st._element.rPr.rFonts.set(qn("w:eastAsia"),"Times New Roman")
st.paragraph_format.line_spacing=1.5; st.paragraph_format.space_after=Pt(6)
for name,size in [("Heading 1",16),("Heading 2",14)]:
    x=d.styles[name]; x.font.name="Times New Roman"; x.font.size=Pt(size); x.font.bold=True
    x.font.color.rgb=NAVY; x._element.rPr.rFonts.set(qn("w:eastAsia"),"Times New Roman")
def P(t="",size=12,bold=False,italic=False,color=None,align=None,spacing=1.5):
    p=d.add_paragraph(); r=p.add_run(t); r.font.size=Pt(size); r.bold=bold; r.italic=italic
    if color:r.font.color.rgb=color
    if align is not None:p.alignment=align
    p.paragraph_format.line_spacing=spacing; return p
def H1(t):
    p=d.add_heading(t,1); p.paragraph_format.space_before=Pt(12); return p
def H2(t):
    p=d.add_heading(t,2); p.paragraph_format.space_before=Pt(8); return p
def B(t):
    p=d.add_paragraph(style="List Bullet"); p.add_run(t).font.size=Pt(12); p.paragraph_format.line_spacing=1.25
def N(t):
    p=d.add_paragraph(style="List Number"); p.add_run(t).font.size=Pt(12); p.paragraph_format.line_spacing=1.25
def T(head,rows,w=None):
    t=d.add_table(rows=1,cols=len(head)); t.style="Table Grid"; t.alignment=WD_TABLE_ALIGNMENT.CENTER
    for i,h in enumerate(head):
        c=t.rows[0].cells[i]; c.text=""; r=c.paragraphs[0].add_run(str(h)); r.bold=True; r.font.size=Pt(11); r.font.color.rgb=NAVY
    for row in rows:
        cs=t.add_row().cells
        for i,v in enumerate(row):
            cs[i].text=""; r=cs[i].paragraphs[0].add_run(str(v)); r.font.size=Pt(11)
    if w:
        for row in t.rows:
            for i,ww in enumerate(w): row.cells[i].width=Inches(ww)
    d.add_paragraph()
def F(path,caption,width=5.0):
    p=d.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path),width=Inches(width))
    c=d.add_paragraph(); c.alignment=WD_ALIGN_PARAGRAPH.CENTER
    r=c.add_run(caption); r.italic=True; r.font.size=Pt(10); r.font.color.rgb=GREY
    c.paragraph_format.line_spacing=1.0
fp=d.sections[0].footer.paragraphs[0]; fp.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=fp.add_run("Page "); r.font.size=10; r.font.color.rgb=GREY
f=OxmlElement("w:fldSimple"); f.set(qn("w:instr"),"PAGE"); fp._p.append(f)

P("BROWSER HISTORY FORENSICS PLATFORM",24,True,color=NAVY,align=WD_ALIGN_PARAGRAPH.CENTER,spacing=1.0)
P("A Local Forensic-Style Investigation Support Tool",15,True,color=TEAL,align=WD_ALIGN_PARAGRAPH.CENTER,spacing=1.0)
d.add_paragraph(); P("PROJECT REPORT",18,True,align=WD_ALIGN_PARAGRAPH.CENTER,spacing=1.0)
d.add_paragraph(); P("Aman Dhobi",16,True,align=WD_ALIGN_PARAGRAPH.CENTER,spacing=1.0)
P("Mangalayatan University, Surat",13,align=WD_ALIGN_PARAGRAPH.CENTER,spacing=1.0)
P("Academic Year 2026-27",12,align=WD_ALIGN_PARAGRAPH.CENTER,spacing=1.0)
d.add_page_break()
H1("Table of Contents")
p=d.add_paragraph(); f=OxmlElement("w:fldSimple"); f.set(qn("w:instr"),'TOC \\o "1-2" \\h \\z \\u'); p._p.append(f)
P("Right-click and choose Update Field in Word to populate page numbers.",10,italic=True,color=GREY)
d.add_page_break()
H1("Abstract")
P("Browser history is a rich source of temporal evidence, but it is scattered across multiple browser profiles and is easily altered. This project presents a local, web-based forensic-style investigation support tool built with Flask and SQLite. The tool acquires browser history read-only, accepts CSV/JSON evidence uploads, preserves each original file with a SHA-256 fingerprint and a unique timestamped filename, and stores parsed records in a relational schema. Investigators can search and filter records, build chronological timelines, detect duplicates without deleting data, manage cases with a chain-of-custody log, and export PDF, CSV and JSON reports. Optional modules provide offline URL heuristics, evidence-derived IP extraction, and an AI assistant that is disabled by default. Security hardening adds single-user login with scrypt password hashing, role-based access, CSRF enforcement, an audit log, and safe download paths. Development was carried out in nine phases using additive database changes only. The result is an educational laboratory tool that supports investigation workflows without making claims of court admissibility or absolute security.")
P("Keywords: browser history, digital forensics, SHA-256, Flask, SQLite, chain of custody, timeline analysis.",11,italic=True)
d.add_page_break()
H1("1. Introduction")
P("Web browsers record a chronological trail of visited pages, page titles, visit counts and timestamps. In an investigation, such a trail can help establish what activity occurred on a machine and when. However, the data is stored in different formats for different browsers, and manual inspection is slow and error-prone. Digital forensic practice also requires that original evidence be preserved and that any analysis be reproducible and verifiable.")
P("This project implements a local investigation platform that brings browser-history acquisition, preservation, analysis and reporting into a single web application. The tool is intentionally scoped as a forensic-style investigation support tool for educational and laboratory use. It does not claim that its output is admissible in court, and it does not assert that the system is completely secure.")
H2("1.1 Scope")
for x in ["Local acquisition of browser history from installed browser profiles, read-only.","Import of browser-history exports in CSV or JSON format.","Preservation of original files with cryptographic hashes and unique filenames.","Search, filtering, timeline construction and read-only duplicate detection.","Case management, chain of custody, role-based access and audit logging.","PDF, CSV and JSON report export."]: B(x)
d.add_page_break()
H1("2. Problem Statement and Objectives")
H2("2.1 Problem Statement")
P("Existing manual approaches require the investigator to locate each browser's database, understand its schema, and copy or query it without altering the original. This is time-consuming, varies between browsers, and offers no built-in mechanism for preserving evidence integrity or for documenting how the evidence was handled.")
H2("2.2 Objectives")
for x in ["To acquire browser history from multiple browsers in a read-only manner.","To preserve imported evidence using SHA-256 hashing and unique, timestamped filenames.","To provide search, inclusive date filtering and chronological timeline views.","To detect duplicate records in a strictly read-only fashion.","To support case management with an auditable chain of custody.","To enforce authentication, role-based access, CSRF protection and audit logging.","To generate professional PDF, CSV and JSON reports from verified database content.","To verify after every development phase that the protected evidence baseline is unchanged."]: N(x)
d.add_page_break()
H1("3. Existing System Limitations (Phase 0 Audit)")
P("A Phase 0 audit of the pre-upgrade project identified the following critical issues, taken from PHASE0_AUDIT_REPORT.md Section 3.")
T(["#","Issue","Impact"],[
["1","Route collision on '/' (home() and index())","One view effectively unreachable"],
["2","permission.html posts to missing routes","Broken links / dead artifact"],
["3","Timestamp filter used startswith()","End filter never matched same-day times"],
["4","Uploads saved with original filename","Re-upload overwrote preserved original"],
["5","Uploaded file saved twice","Redundant writes"],
["6","No authentication, roles or CSRF; hardcoded key","Open access to all routes"],
["7","No path validation on download/preserve","Path traversal possible"],
["8","Full records stored in cookie session","Large histories exceeded cookie limit"],
["9","No cases, custody, threat intel or risk scoring","Missing advanced capabilities"],
["10","Stale duplicate DB inside app/","Ambiguous data source"],
["11","Charts depended on CDN Chart.js","Offline use failed silently"],
["12","No granularity switch in timeline UI","Coarse timeline view"]],[0.4,4.2,2.0])
d.add_page_break()
H1("4. Proposed System")
P("The upgrade was implemented in place over nine phases. Every database change was additive (CREATE TABLE IF NOT EXISTS); no existing row was modified or deleted.")
T(["Phase","Focus","Additive schema / key outcome"],[
["1","Core fixes","analysis_sessions; route, filter, upload, traversal, cookie, CDN fixes; login + roles"],
["2","Cases & custody","cases, case_evidence, custody_log"],
["3","Threat intelligence","threat_findings; offline heuristics; opt-in VirusTotal"],
["4","IP intelligence","ip_findings; evidence-derived IP literals only"],
["5","AI assistant","ai_interactions; default OFF; provider-agnostic"],
["6","Multi-device & roles","investigators, case_notes; compare endpoint"],
["7","Forensic reports","No schema change; reportlab PDF, CSV, JSON"],
["8","UI & security hardening","audit_log; CSRF 403 enforcement"],
["9","Final regression","Full regression, secret scan, baseline verification"]],[0.7,1.8,4.1])
d.add_page_break()
H1("5. Architecture")
P("The application follows a layered architecture. Data sources feed the Flask web layer, which exposes 35 URL rules (app.url_map, fresh count). The web layer delegates to core modules, which use two SQLite databases and a preserved-uploads folder. Charts use a locally bundled Chart.js.")
F(FIG/"architecture.png","Figure 1: Layered system architecture (35 URL rules including static).",5.6)
d.add_page_break()
H1("6. Technology Stack")
T(["Layer","Technology","Use in this project"],[
["Language","Python 3","Application logic and core modules"],
["Web framework","Flask 3.1.3, Jinja2","Routing, templates, session handling"],
["Database","SQLite 3","evidence.db (12 tables), browser_history_store.db (2 tables)"],
["Front-end","HTML/CSS, Chart.js 4.4.0 (local)","Dark theme, offline charts"],
["Testing","Playwright (Chromium)","Real-browser UI regression on isolated DB"],
["Reporting","ReportLab, CSV, JSON","Professional forensic report exports"],
["Documentation","python-docx, python-pptx","Report and deck generation"]],[1.1,2.0,3.5])
d.add_page_break()
H1("7. Database Design")
P("Fresh inspection of sqlite_master found 14 application tables: 12 in evidence.db and 2 in browser_history_store.db.")
F(FIG/"er_diagram.png","Figure 2: Entity-relationship diagram derived from sqlite_master (14 tables).",5.3)
H2("7.1 Table inventory")
T(["Database","Tables"],[
["browser_history_store.db","urls, visits"],
["evidence.db","evidence, evidence_records, analysis_sessions, cases, case_evidence, custody_log, case_notes, threat_findings, ip_findings, ai_interactions, investigators, audit_log"]],[1.9,4.7])
H2("7.2 Core entities")
for x in ["evidence: id (PK), source_type, browser_name, original_name, file_path, sha256, import_timestamp.","evidence_records: id (PK), evidence_id (FK), url, title, timestamp, domain, record_hash.","urls / visits: legacy store with 35 URLs and 357 visits in the protected baseline.","cases / case_evidence / custody_log: case metadata, evidence linkage and custody events."]: B(x)
d.add_page_break()
H1("8. Module Description")
mods=[("store / timeline / duplicates","Filtered querying, hour/day/week/month buckets, read-only duplicate fingerprinting."),("analysis_sessions","Large record sets stored server-side; cookie holds only a token."),("custody","Case creation, status, notes, evidence linking, chain-of-custody events."),("threat_intel","Offline heuristics that never visit URLs; optional VirusTotal via VIRUSTOTAL_API_KEY."),("ip_intel","IP literals from evidence only; explicit disclaimer they are not the visitor's IP."),("ai_assistant","Provider-agnostic, disabled by default, prompt grounded in real database facts."),("multidevice","Investigator roles and read-only cross-evidence timeline comparison."),("forensic_report","Gathers real database content into PDF, CSV and JSON exports."),("csrf / audit","Session-bound CSRF tokens, constant-time compare, security event log."),("auth / browser_detection","Single-user scrypt credential store; MSIX Firefox and Brave profile detection.")]
for i,(n,desc) in enumerate(mods,1):
    H2(f"8.{i}  {n}"); P(desc)
d.add_page_break()
H1("9. Security Design")
for x in ["Single-user login with Werkzeug scrypt password hashing; no plaintext secret.","SECRET_KEY from FORENSICS_SECRET_KEY, otherwise random per-process key (restart logout).","Roles: admin (full), investigator, viewer (read-only; all POST blocked).","CSRF token on every POST; missing/invalid token returns 403 and writes an audit entry.","Safe path resolver blocks traversal on download and preserve endpoints.","Secrets excluded from version control via .gitignore.","API keys read only from environment; no evidence file transmitted externally."]: B(x)
P("Note: these controls reduce common risks but do not make the system absolutely secure. The tool is intended for a controlled laboratory environment.",11,italic=True)
d.add_page_break()
H1("10. Forensic Integrity")
P("Original uploads are preserved with a UTC timestamp plus SHA-256 prefix filename, so re-uploading creates a distinct copy instead of overwriting. SHA-256 is computed per file and per canonical record. Schema changes are additive only. A reproducible baseline tool records hashes of all original uploads and content checksums of core tables.")
F(FIG/"integrity_flow.png","Figure 3: Upload-to-verification integrity flow.",5.5)
H2("10.1 Baseline compare (protected evidence)")
T(["Artifact","Baseline value"],[
["Original upload hashes","83 files, all SHA-256 values matched"],
["browser_history_store.db","urls = 35 rows; visits = 357 rows (checksums matched)"],
["evidence.db","evidence = 210 rows; evidence_records = 495 rows (original baseline)"]],[2.2,4.4])
d.add_page_break()
H1("11. Testing")
P("All UI tests ran with Playwright Chromium against an isolated test database and upload folder. The original evidence database and uploads were never used for test writes. Counts are per phase; no grand total is computed because phase suites overlap with the final regression.")
T(["Suite","Result","Coverage"],[
["Phase 1 UI","23/23 PASS","Login, navigation, timeline buckets, duplicate upload, filters, offline charts, traversal"],
["Phase 1 API","9/9 PASS","API endpoint checks"],
["Phase 2","8/8 PASS","Cases, status, notes, links, custody events"],
["Phase 3","5/5 PASS","Threats page, not-configured state, offline scan"],
["Phase 4","4/4 PASS","IP page, disclaimer, offline extraction"],
["Phase 5","3/3 PASS","Assistant OFF state, no-data-sent path"],
["Phase 6","4/4 PASS","Team page, case create, compare page"],
["Phase 7","5/5 PASS","PDF/CSV/JSON export with real byte sizes"],
["Phase 8","29/29 PASS","CSRF 403, audit, uploads, filters, exports, traversal"],
["Final regression","40/40 PASS","Final full-system regression (Phase 9)"]],[1.5,1.1,4.0])
P("Not live-tested: VirusTotal, AI provider and IP country lookup with real API keys. The graceful not-configured path was tested instead.",11,italic=True)
d.add_page_break()
H1("12. Results with Screenshots")
P("The figures below are real screenshots captured with Playwright from an isolated test database. The account label is the dummy test user 'admin'. No real browsing URL, password or API key value appears in any screenshot.")
shots=[("fig_dashboard.png","Investigation dashboard with DB-backed statistics."),("fig_browsers.png","Browser and profile selection with read-only import."),("fig_cases.png","Investigation cases and chain-of-custody entry."),("fig_threats.png","Threat Intelligence in offline, not-configured state."),("fig_assistant.png","AI Assistant in default OFF/offline state."),("fig_reports.png","Professional forensic report export page."),("fig_audit.png","Security audit log with login and CSRF events."),("fig_ipintel.png","IP Intelligence with evidence-derived literals."),("fig_team.png","Investigators and roles management.")]
for i,(fn,cap) in enumerate(shots,1):
    F(SC/fn,f"Figure {i+3}: {cap} (isolated test database).",5.0)
d.add_page_break()
H1("13. Limitations")
for x in ["Live VirusTotal, AI provider and IP country-lookup calls were not tested; only the graceful not-configured path was exercised.","If FORENSICS_SECRET_KEY is not set, a random per-process key is used and users are logged out on restart.","The credential store is single-user; no multi-account registration or recovery flow.","Browser history is inherently incomplete: deletions, private browsing and other devices are not captured.","No user identity or precise location can be concluded from browser history alone.","Heuristic threat findings are observations, not proof; AI output is unverified.","This is a forensic-style investigation support tool for educational use. No court-admissibility claim and not '100% secure'."]: B(x)
d.add_page_break()
H1("14. Future Scope")
for x in ["Deleted-history recovery from SQLite free pages (research feature).","Private/incognito session detection heuristics with uncertainty labels.","Interactive D3-based timeline visualisation with drill-down.","Deeper cross-case correlation with graph-based link analysis.","Configurable retention and export policies for long-term archives."]: B(x)
P("These are proposals only; not implemented in the current version.",11,italic=True)
H1("15. Conclusion")
P("The Browser History Forensics Platform centralises acquisition, preservation, analysis and reporting of browser history in a single local web application. Nine phases of additive development addressed the critical issues found in the Phase 0 audit and introduced case management, chain of custody, threat and IP intelligence, an optional AI assistant, professional reports and security hardening. The protected baseline of 35 URLs, 357 visits, 210 evidence items, 495 evidence records and 83 original upload hashes was re-verified unchanged after every phase. The tool is delivered as an educational forensic-style investigation support tool with clearly documented limitations.")
d.add_page_break()
H1("16. References")
for i,r in enumerate(["Python Software Foundation. Python 3 documentation. https://docs.python.org/3/","Pallets Projects. Flask 3.1 documentation. https://flask.palletsprojects.com/","SQLite Consortium. SQLite documentation. https://www.sqlite.org/docs.html","Chart.js Team. Chart.js 4.4 documentation. https://www.chartjs.org/docs/","Microsoft. Playwright documentation. https://playwright.dev/python/","ReportLab. ReportLab user guide.","NIST. SP 800-86, Guide to Integrating Forensic Techniques into Incident Response.","Project source: README.md, FINAL_REPORT.md, PHASE0_AUDIT_REPORT.md, PHASE1-8_CHANGELOG.md, app/routes.py, app/core/*.py."],1):
    p=d.add_paragraph(); p.paragraph_format.left_indent=Inches(0.3); r=p.add_run(f"[{i}] {r}"); r.font.size=Pt(11)
d.add_page_break()
H1("Appendix A - Setup Steps")
p=d.add_paragraph(); p.paragraph_format.line_spacing=1.0
for ln in ["cd C:/Users/amana/Browser-History-Forensics-WORK","python -m venv .venv",".venv/Scripts/pip install -r requirements.txt",".venv/Scripts/python app.py","","# Open http://127.0.0.1:5000 and complete /setup on first run.","# Verify baseline:"," .venv/Scripts/python phase1_baseline.py"]:
    r=p.add_run(ln+"\n"); r.font.name="Consolas"; r.font.size=Pt(10); r._element.rPr.rFonts.set(qn("w:eastAsia"),"Consolas")
H1("Appendix B - Environment Variable Names")
T(["Variable","Purpose"],[
["FORENSICS_SECRET_KEY","Stable session signing key"],
["FORENSICS_USERNAME / FORENSICS_PASSWORD","First-run credential seeding"],
["FORENSICS_TEST_DB","Test-only alternate evidence database"],
["FORENSICS_UPLOAD_DIR","Test-only alternate upload folder"],
["VIRUSTOTAL_API_KEY","Enables opt-in reputation checks"],
["AI_ENABLED / AI_API_KEY","Enables the AI assistant (OFF by default)"],
["AI_BASE_URL / AI_MODEL","OpenAI-compatible provider endpoint and model"]],[2.6,4.0])
d.save(OUT)
print("FINAL SAVED",OUT,OUT.stat().st_size,"images",len(d.inline_shapes),"tables",len(d.tables))
