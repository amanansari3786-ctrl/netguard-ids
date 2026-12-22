# -*- coding: utf-8 -*-
"""Build docs/Project_Report.docx from verified project facts. Output inside docs/ only."""
import json
from pathlib import Path

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
DOCS = ROOT / "docs"
FIG = DOCS / "figures"
SCR = FIG / "screens_final"
spec = {"page": {"width_mm": 210, "height_mm": 297, "margins_mm": {"top": 18, "bottom": 18, "left": 18, "right": 18}},
        "header": "Browser History Forensics - Academic Project Report",
        "footer": "Aman Dhobi | Mangalayatan University, Surat",
        "footer_page_numbers": True,
        "styles": [{"name": "SmallNote", "base": "Normal", "font": "Calibri", "size_pt": 9, "color": "555555"}],
        "blocks": []}
B = spec["blocks"]
def h(t, lvl=1): B.append({"type": "heading", "level": lvl, "text": t})
def p(t): B.append({"type": "paragraph", "text": t})
def note(t): B.append({"type": "paragraph", "text": t, "style": "SmallNote"})
def bullets(items): B.append({"type": "bullet_list", "items": items})
def table(header, rows): B.append({"type": "table", "header": header, "rows": rows, "style": "Table Grid"})
def img(path, caption, width=165):
    B.append({"type": "image", "path": str(path), "width_mm": width})
    note(caption)
def pb(): B.append({"type": "page_break"})

# 1 Title page
h("BROWSER HISTORY FORENSICS", 1)
p("A Local Forensic-Style Investigation Support Tool")
p("PROJECT REPORT")
note("Submitted in partial fulfilment of the requirements for the academic year 2026-27")
p("Author: Aman Dhobi")
p("Programme: Cybersecurity")
p("Institution: Mangalayatan University, Surat")
p("Project repository: Browser-History-Forensics-WORK (local Flask application)")
note("This document describes only features present in the source code and verified in phase-wise tests. It makes no claim of court admissibility or absolute security.")
pb()

# 2 Abstract
h("ABSTRACT")
p("Browser history is a rich source of timeline evidence, but raw browser databases are difficult to inspect without altering them. This project presents a local, browser-based forensic-style investigation support tool that reads browser history in read-only mode, accepts CSV/JSON evidence exports, preserves every uploaded original byte-for-byte, and stores derived findings in SQLite. Each preserved file and each canonical record receives a SHA-256 hash. Development followed an additive pattern: new tables were introduced with CREATE TABLE IF NOT EXISTS and no original evidence row was deleted or edited.")
p("The protected baseline consists of 35 URLs, 357 visits, 210 evidence items, 495 evidence records and 83 original upload hashes. All were re-verified after every development phase. Playwright tests against an isolated test database covered eight development phases (23+9, 8, 5, 4, 3, 4, 5 and 29 checks) followed by a final regression of 40/40. The tool includes case handling, custody logging, offline threat heuristics, evidence-derived IP observations, an opt-in AI assistant, multi-device comparison, PDF/CSV/JSON reports, login with roles and CSRF protection. Optional external services (VirusTotal, AI providers) are configurable by environment variable but were not live-tested.")
p("Keywords: browser history, digital forensics, SHA-256, chain of custody, Flask, SQLite, read-only acquisition, timeline analysis.")
pb()

# 3 Introduction
h("1. INTRODUCTION")
p("Investigators often need to answer simple questions about a browser history export: which sites were visited, when, from which browser profile, and whether the evidence file has changed since acquisition. Manual inspection of SQLite browser databases is error-prone and can accidentally modify the very data under examination.")
p("This tool provides a controlled local workflow: select a browser profile for read-only acquisition or upload an export; preserve the original file under a unique timestamped name; hash it with SHA-256; parse records into a working analysis set; then search, filter, chart and report. The application is deliberately described as a forensic-style investigation support tool. It assists analysis; it does not certify evidence for legal proceedings and it does not guarantee security against all threats.")
p("Scope: local single-user deployment; supported inputs are CSV/JSON exports and local browser history databases (Firefox places.sqlite and Chromium-family History files). Only history you are authorised to examine should be analysed.")
pb()

# 4 Problem and objectives
h("2. PROBLEM STATEMENT AND OBJECTIVES")
p("Problem: an earlier prototype collected browser history and produced CSV/PDF reports, but it had correctness, safety and usability gaps (recorded in the Phase 0 audit). Uploads could overwrite preserved originals, filters could silently miss same-day records, two routes competed for the dashboard URL, charting depended on an external CDN, there was no login or CSRF protection, and several advanced analysis modules were absent.")
h("2.1 Objectives", 2)
bullets([
 "Preserve original evidence byte-for-byte and prove it with SHA-256 hashes.",
 "Read local browser history without writing to browser profile databases.",
 "Correct the timestamp filter, route collision and upload overwrite flaws found in Phase 0.",
 "Provide search, domain/date/browser filters, chronological timeline and duplicate detection.",
 "Add case management, chain of custody, offline threat heuristics and evidence-derived IP observations.",
 "Offer opt-in AI assistance and multi-device comparison without exposing evidence by default.",
 "Generate CSV and PDF reports with hashes and methodology notes.",
 "Protect the local tool with login, roles, CSRF tokens, safe path handling and an audit log.",
 "Verify each phase with real-browser tests while keeping the protected baseline unchanged."])
pb()

# 5 Existing system limitations
h("3. EXISTING SYSTEM LIMITATIONS (PHASE 0 AUDIT)")
table(["Area", "Limitation observed before the upgrade", "Resolution approach"], [
 ["Routing", "Two handlers both claimed '/' (app home and dashboard blueprint).", "Removed the duplicate home handler; dashboard is the single root."],
 ["Permission flow", "Templates posted to /permission/confirm and /import-cancel, but those routes did not exist.", "Added both routes and verified the select -> confirm -> import chain."],
 ["Date filter", "startswith() matching made same-day end-time filters fail.", "Inclusive string comparison; bare date end expands to 23:59:59."],
 ["Upload integrity", "Re-upload of the same name overwrote the preserved original; /upload saved the file twice.", "Unique UTC timestamp + SHA-256 prefix filename; single byte-for-byte write."],
 ["Access control", "No login, roles or CSRF; SECRET_KEY hardcoded in source.", "Login with scrypt password hash, role guard, CSRF token, key from environment."],
 ["Path safety", "Download and preserve endpoints accepted traversal-style paths.", "Safe resolver restricted to the configured upload directory."],
 ["Session size", "Full records were stored in a browser cookie; large imports exceeded the limit.", "Server-side analysis sessions keyed by a short token in the cookie."],
 ["Charting", "Chart.js loaded from a CDN; offline use failed silently.", "Vendored local Chart.js asset."],
 ["Analytics", "No day/week/month switch in the UI; no duplicate display; no DB-backed live counters.", "Bucket selector, read-only duplicate groups, direct SQLite counts."],
 ["Advanced modules", "No cases, custody, threat/IP views, assistant, comparison or audit log.", "Added incrementally in Phases 2-8."]])
note("Phase 0 also found a stale duplicate DB copy under app/ and noted that most of the original 210 evidence rows were legacy-unified-store entries. Per the preservation rule, none were deleted.")
pb()

# 6 Proposed system
h("4. PROPOSED SYSTEM")
p("The upgraded application is a Flask blueprint served by a local web browser. It keeps two concerns separate: a protected legacy store (urls, visits) that is only read, and a working analysis set held in server-side sessions. Evidence rows and their canonical records live in evidence.db. New capabilities were introduced module by module:")
table(["Phase", "Modules introduced / changed", "Verification"], [
 ["P1 Core", "Routes, server-side sessions, inclusive filters, safe uploads, local Chart.js, duplicate detection, DB-backed stats", "23 UI + 9 API checks"],
 ["P2 Cases", "cases, case_evidence, custody_log tables; case detail view", "8 checks"],
 ["P3 Threat Intel", "offline heuristics, risk score, opt-in VirusTotal", "5 checks"],
 ["P4 IP Intel", "IP literals extracted from evidence text; no visitor-IP inference", "4 checks"],
 ["P5 Assistant", "default-OFF, provider-agnostic, grounded in DB facts", "3 checks"],
 ["P6 Comparison", "investigators, case_notes, multi-device shared-domain view", "4 checks"],
 ["P7 Reports", "forensic PDF plus CSV/JSON export", "5 checks"],
 ["P8 Security/UI", "CSRF guard, audit log, login roles, safe paths", "29 checks"],
 ["P9 Final", "full regression and baseline re-verification", "40/40 checks"]])
note("Phase-wise counts are reported exactly as recorded in FINAL_REPORT.md. They are intentionally not summed into a grand total to avoid double counting.")
pb()

# 7 Architecture
h("5. ARCHITECTURE")
p("The architecture is layered: data sources (browser profiles and uploaded exports) feed the Flask web layer; the web layer calls focused core modules; results are stored in SQLite and preserved files. Diagram source facts were taken from app.url_map and sqlite_master: 35 URL rules, 12 tables in evidence.db and 2 in browser_history_store.db.")
img(FIG / "architecture.png", "Figure 1 - Layered architecture of the forensic-style investigation support tool.")
p("Request flow for a typical investigation: the user logs in; selects a browser or uploads a file; the tool acquires records read-only; records are normalised into a server-side session; the dashboard, timeline and investigate views read that working set; direct SQLite counts populate the DB-stat cards; reports render from the same records with hashes.")
pb()

# 8 Tech stack
h("6. TECHNOLOGY STACK")
table(["Layer", "Technology", "Use"], [
 ["Backend", "Python 3.x, Flask 3.x, Jinja2", "Routes, templates, session handling, JSON API"],
 ["Storage", "SQLite 3", "Legacy store, evidence DB, analysis sessions, findings, audit"],
 ["Acquisition", "sqlite3 read-only adapters", "Firefox places.sqlite and Chromium History files"],
 ["Charts", "locally bundled Chart.js", "Hour/day/week/month activity charts, offline"],
 ["Reports", "ReportLab / CSV / JSON", "Forensic PDF exports and structured data export"],
 ["Testing", "Playwright (headless Chromium)", "Real-browser UI tests and documentation screenshots"],
 ["Documentation", "python-docx, python-pptx, Pillow", "This report, the presentation and diagrams"],
 ["Packaging", "PyInstaller spec, install.ps1 / install.bat", "Optional local Windows distribution"]])
pb()

# 9 Database design
h("7. DATABASE DESIGN")
p("All 14 tables were enumerated from sqlite_master at documentation time. Column names shown in the ER diagram come directly from PRAGMA table_info, not from memory. Evidence.db holds 12 tables; the legacy browser_history_store.db holds urls and visits.")
img(FIG / "er_diagram.png", "Figure 2 - Entity relationship diagram generated from the real SQLite schema.", width=165)
table(["Table group", "Tables", "Purpose"], [
 ["Legacy store", "urls, visits", "Protected baseline of 35 URLs and 357 visits; read-only"],
 ["Evidence chain", "evidence, evidence_records", "Preserved file metadata, SHA-256, canonical record hashes"],
 ["Sessions", "analysis_sessions", "Server-side working records keyed by token"],
 ["Cases", "cases, case_evidence, case_notes, custody_log, investigators", "Case linkage, notes, roles and custody events"],
 ["Findings", "threat_findings, ip_findings, ai_interactions", "Offline heuristics, evidence-derived IPs, assistant interactions"],
 ["Audit", "audit_log", "Login and security-relevant events"]])
pb()

# 10 Modules
h("8. MODULE DESCRIPTION")
p("store / forensics / timeline: read the legacy store, normalise records, build hour/day/week/month buckets, top domains/titles and frequency statistics. duplicates: flags repeated URLs read-only. evidence_db and upload: preserve originals and write evidence rows and canonical records. custody: records evidence_imported and other custody events. threat_intel: offline URL heuristics plus optional VirusTotal when a key is configured. ip_intel: regex-extracts IP literals from evidence text and explicitly disclaims visitor-IP inference. ai_assistant: default-OFF; when enabled it sends only aggregate counts and top domains, labels confirmed facts versus assumptions, and stores the interaction. multidevice: compares shared domains across evidence linked to a case. forensic_report: generates PDF/CSV/JSON. auth, csrf and audit: login, scrypt hashes, role checks, token enforcement and event logging.")
pb()

# 11 Security design
h("9. SECURITY DESIGN")
bullets([
 "Authentication: username and scrypt password hash in a gitignored local auth file; credentials read by tests from environment variables.",
 "Authorisation: viewer role is read-only; privileged actions require the appropriate role.",
 "CSRF: a hidden token is required on every POST; tokenless or invalid POSTs return HTTP 403 and are logged.",
 "Path safety: downloads and preservation resolve only inside the configured upload directory.",
 "Secrets: API keys and SECRET_KEY are read from environment variables; no secret is stored in source or docs.",
 "Audit: login and security-relevant events are written to audit_log.",
 "Default-off external calls: no evidence file is sent to VirusTotal, IP lookup or an AI provider unless the user configures and enables it."])
p("Honest limitation: this is local-tool hardening, not a claim that the application is hack-proof or that it satisfies any formal security standard.")
pb()

# 12 Forensic integrity
h("10. FORENSIC INTEGRITY")
p("Integrity rests on four concrete mechanisms. First, an uploaded file's exact bytes are hashed with SHA-256 before parsing and saved once under a unique name of the form UTCstamp_hashprefix_originalname; an existing file of the same name is never overwritten. Second, every canonical record receives its own record_hash. Third, the schema is additive only - new tables use CREATE TABLE IF NOT EXISTS and no original row is modified. Fourth, the 83 original upload hashes and the row counts/checksums of protected tables are re-computed after each phase.")
img(FIG / "integrity_flow.png", "Figure 3 - Upload-to-verification integrity flow.")
h("10.1 Current baseline note (Step 1 investigation)", 2)
p("At documentation time the real dashboard showed 212 evidence items and 496 evidence records instead of the 210/495 protected baseline. Read-only investigation identified exactly two added evidence rows created by repeated uploads of a dummy file named bhf_click_test.csv on 2026-11-23 (created_at 15:03:01Z and 15:05:11Z, SHA-256 prefix 51F2D7406266, ids 71e9f8874d9043a18e72f42fd692c468 and 17b1b8ae164f4ae193667221c466aad3), one added evidence record (id bf7fcfc0ccf649a79c5b94f50c9ca502, URL https://example.com/clicktest) and two matching new files in uploads/. All 83 original hashes still matched; the legacy store remained 35 urls / 357 visits. Nothing was deleted or restored; the decision is left to the project owner. Full details: docs/STEP1_baseline_investigation.md.")
pb()

# 13 Testing
h("11. TESTING")
p("Tests were executed in real Chromium via Playwright against an isolated test database and upload folder (FORENSICS_TEST_DB and FORENSICS_UPLOAD_DIR). The protected database and uploads were never used as test targets.")
table(["Phase", "Focus", "Result"], [
 ["P1", "Core routes, upload, filters, charts, API", "23/23 UI + 9/9 API PASS"],
 ["P2", "Cases and custody", "8/8 PASS"],
 ["P3", "Threat Intel (offline path)", "5/5 PASS"],
 ["P4", "IP Intel (evidence-derived)", "4/4 PASS"],
 ["P5", "Assistant default-OFF path", "3/3 PASS"],
 ["P6", "Comparison and roles", "4/4 PASS"],
 ["P7", "Reports (PDF/CSV/JSON)", "5/5 PASS"],
 ["P8", "CSRF, audit, security", "29/29 PASS"],
 ["P9", "Final regression", "40/40 PASS"]])
note("Counts are phase-wise and are not added together; the final regression (40/40) is the authoritative end-to-end result.")
pb()

# 14 Results with screenshots
h("12. RESULTS WITH SCREENSHOTS")
p("The following screenshots were captured from the isolated dummy database at 1920x1080. They contain only example.com-style sample records; no real browsing history, real username, API key or secret appears. Captions state what each view demonstrates.")
for fn, cap in [
 ("fig_dashboard.png", "Figure 4 - Dashboard: counters, filters, activity chart and recent records."),
 ("fig_browsers.png", "Figure 5 - Browser/profile selection with read-only import information."),
 ("fig_cases.png", "Figure 6 - Case list with sample documentation case."),
 ("fig_threats.png", "Figure 7 - Threat Intel view: offline heuristic findings."),
 ("fig_assistant.png", "Figure 8 - AI Assistant shown OFF by default."),
 ("fig_reports.png", "Figure 9 - Forensic report generation screen."),
 ("fig_audit.png", "Figure 10 - Audit log of local events."),
 ("fig_ipintel.png", "Figure 11 - IP Intel view with evidence-derived sample IP."),
 ("fig_team.png", "Figure 12 - Team and roles view."),
 ("fig_timeline.png", "Figure 13 - Chronological timeline with bucket selector.")]:
    img(SCR / fn, cap, width=170)
pb()

# 15 Limitations
h("13. LIMITATIONS")
bullets([
 "VirusTotal, IP country/ASN lookup and AI provider calls are optional and API-key configurable; only the not-configured path was tested, not live external calls.",
 "AI output is unverified by design and must be checked against the evidence.",
 "If the SECRET_KEY environment variable is absent, a random key is used and users are logged out on server restart.",
 "The tool is single-user oriented; it is not a multi-tenant platform.",
 "The filter panel and timeline chart can be clipped on screens narrower than 1920 px; a responsive layout is future work. Even at 1920 px the dashboard filter panel's right-side controls remain tight (observed in the captured screenshot).",
 "Dashboard counters intentionally use different scopes (active filtered set, current 50-row page, unique URLs of that page, unique URLs of the filtered set, and full SQLite table counts). They must not be compared as if they were one number.",
 "The Step 1 baseline change (212/496 and two new upload files) is documented but unresolved by decision of the project owner.",
 "No claim of court admissibility, 100% security or hack-proof operation is made."])
pb()

# 16 Future scope
h("14. FUTURE SCOPE")
bullets([
 "Responsive CSS so all filter controls fit on 1366x1600-wide screens.",
 "Formal chain-of-custody export with investigator signatures.",
 "Configurable hash algorithms alongside SHA-256.",
 "Optional full-text indexing of evidence titles and notes.",
 "Multi-user accounts with per-case access control.",
 "Live external enrichment with explicit consent and an audit record of every request.",
 "A separate verification utility that recomputes the baseline manifest independently of the application."])
pb()

# 17 Conclusion
h("15. CONCLUSION")
p("The project delivers a working local forensic-style investigation support tool built incrementally from a flawed prototype. Read-only acquisition, SHA-256 preservation, additive schema changes and repeated baseline verification protect the original evidence while the tool gains analysis, case, reporting and security features. Phase-wise real-browser tests culminated in a 40/40 final regression. The remaining baseline change is fully documented and awaits the owner's decision; optional external integrations and responsive layout are clearly identified as future work.")
pb()

# 18 References
h("16. REFERENCES")
bullets([
 "Project README.md - setup and feature overview.",
 "FINAL_REPORT.md - phase summary, test results and honest limitations.",
 "PHASE0_AUDIT_REPORT.md - pre-upgrade bug inventory.",
 "PHASE1_BASELINE_MANIFEST.txt and FINAL_BASELINE_COMPARE.txt - protected baseline.",
 "PHASE1-PHASE8 CHANGELOG files and baseline check manifests.",
 "docs/STEP1_baseline_investigation.md - current read-only baseline investigation.",
 "Source code: app/routes.py, app/core/*.py, app/templates/*.html.",
 "SQLite system catalogs: sqlite_master and PRAGMA table_info on both databases.",
 "Flask, Jinja2, SQLite, Playwright and python-docx documentation."])
pb()

# 19 Appendix A
h("APPENDIX A - SETUP STEPS")
bullets([
 "Create a Python virtual environment and install requirements.txt.",
 "Run install.bat (Windows) or install.ps1 for the local setup and browser-profile detection.",
 "Start the app with start.bat or start_fixed.py; open http://127.0.0.1:5000.",
 "Log in with the locally configured account (credentials are stored in gitignored auth.json).",
 "For isolated testing, set FORENSICS_TEST_DB and FORENSICS_UPLOAD_DIR to test paths before starting the test server.",
 "Run the phase test scripts or the final regression script from the project root.",
 "Build documentation with python-docx / python-pptx; diagrams are generated from sqlite_master facts."])
pb()

# 20 Appendix B
h("APPENDIX B - ENVIRONMENT VARIABLE NAMES ONLY")
p("No values are listed here. Names only:")
table(["Variable", "Purpose"], [
 ["FORENSICS_SECRET_KEY", "Stable Flask session key across restarts"],
 ["FORENSICS_USERNAME", "Test login username"],
 ["FORENSICS_PASSWORD", "Test login password"],
 ["FORENSICS_TEST_DB", "Path to isolated test SQLite database"],
 ["FORENSICS_UPLOAD_DIR", "Path to isolated test upload folder"],
 ["VIRUSTOTAL_API_KEY", "Optional VirusTotal enablement"],
 ["AI_ENABLED", "Enable/disable AI assistant"],
 ["AI_BASE_URL", "OpenAI-compatible provider base URL"],
 ["AI_MODEL", "Model identifier for assistant"],
 ["AI_API_KEY", "Optional AI provider key"]])

out = DOCS / "Project_Report.docx"
spec_path = DOCS / "_report_spec.json"
spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")
print("spec blocks:", len(B), "spec:", spec_path)
