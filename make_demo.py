import os
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

OUT = "College_Submission/Practical_Demonstration_Guide.docx"
os.makedirs("College_Submission", exist_ok=True)
doc = Document()
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(11)

def title(text, size=20):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(size)
    return p

def heading(text, size=14):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = True
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x63)
    return p

def body(text, bold=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    return p

# Title
title("Practical Demonstration Guide")
p = doc.paragraphs[-1]
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
title("Browser History Forensics - Step-by-Step Demo", 16)
doc.add_paragraph()
body("This guide walks an examiner, faculty evaluator, or student through a complete live demonstration of the")
body("Browser History Forensics application. Each step lists the action, the expected visual result, the")
body("screenshots to capture, and the point to explain to the audience. Suggested screenshots are shown in")
body("square brackets [ ] and can be replaced with real captures from a clean run.")

# Session 1
heading("Session 1 - Application Setup and Startup")
body("1. Open a terminal and navigate to the project root (the folder containing app/, sample_data/, requirements.txt).", bold=True)
body("2. Create and activate the virtual environment:")
body("     python -m venv .venv")
body("     .venv\\Scripts\\activate        # on Windows")
body("3. Install the dependencies:")
body("     pip install -r requirements.txt")
body("4. Start the app:")
body("     start.bat          # or: .venv\\Scripts\\python.exe app.py")
body("5. Open http://127.0.0.1:5000/ in a browser (the grader's machine or the same terminal).")
body("Screenshot [01] -> browser history forensics home page with the dark sidebar, title, and the 'Browse'/'Upload'/'Import'/'Evidence' navigation tabs.")
body("Explain: The app is a Flask app. The dark theme is a deliberate cybersecurity aesthetic. The root route renders home.html, which contains the navigation.")

# Session 2
heading("Session 2 - Uploading Evidence")
body("1. On the home/dashboard page, note the Upload section and the Select Browser dropdown.")
body("2. Click 'Browse files' (or drag a CSV/JSON into the upload box).")
body("3. Select sample_data/sample_chrome.csv (or sample_chrome.json).")
body("4. Click 'Upload'.")
body("5. Observe the confirmation message and the row added to the evidence table.")
body("Screenshot [02] -> upload page with the file browser drop zone and the 'Upload' button highlighted.")
body("Explain: The app uses the unified SQLite store. The original file is preserved byte-for-byte in uploads/ and a SHA-256 integrity hash is computed. The uploads are stored as parsed records, not as a copy of the file itself.")
body("Note: Demonstrations often fail on the first attempt. The recommended action is explained above before the failure mode: ensure .venv is activated and requirements are installed. If the upload returns an error, the store connection fails because the virtual environment was not activated; activating the venv and retrying resolves it.")

# Session 3
heading("Session 3 - Browser and Profile Selection")
body("1. On the dashboard, open the 'Select Browser' page (from the navigation).")
body("2. Select the desired source browser from the browser profile dropdown (e.g., 'Chrome' or 'Firefox').")
body("3. The page shows the resolved database/profile path for that browser.")
body("Screenshot [03] -> browser selection page with the Chromium and Firefox profile options.")
body("Explain: Chromium and Firefox use different schemas, so each adapter is unit-tested separately. The adapters read the native SQLite/JSON formats and convert per-source timestamps (1601-01-01 Chrome, 1970-01-01 Firefox) into ISO format. Never assume identical schemas between the two adapters.")
body("Note: The purpose of this section is to verify the adaptation layer. Also explain that timestamps are normalized per-source epoch before being joined.")

# Session 4
heading("Session 4 - Permission Confirmation")
body("1. Return to the dashboard and open the 'Import' section.")
body("2. The permission page asks the user to confirm the source browser profile and the import action.")
body("3. Toggle the on/off switch to 'On', then click 'Confirm Import'.")
body("4. The app reads the source browser database, parses records, and loads them into the unified SQLite store.")
body("5. A confirmation message is displayed; the dashboard updates with the newly imported records.")
body("6. To abort, toggle the switch off and click 'Cancel' - no records are read.")
body("Screenshot [04] -> permission confirmation page with the on/off switch and Confirm/Cancel buttons.")
body("Explain: The app never reads browser data until the user explicitly confirms 'On' and clicks Confirm Import. Choosing 'No' aborts without reading any browser data. This respects privacy and mirrors the forensic principle of explicit informed consent.")
body("Explain the multi-step flow: Select Browser -> Permission -> Confirm -> Import, all tied together by a session key (in-memory store keyed by session id).")

# Session 5
heading("Session 5 - Dashboard Analysis and Statistics")
body("1. After import, the dashboard now shows the integrated dashboard with statistics cards at the top.")
body("2. Observe the Statistics Breakdown card and the chart (Activity Timeline) using Chart.js.")
body("3. Scroll to the Filter panel (Search & Filters) and try a domain search or a date range.")
body("4. Scroll down to the tables: Top Domains, Repeated Visits, and the per-source summary block.")
body("5. Note the Evidence SHA-256 block and the Activity by Source Browser table.")
body("Screenshot [05] -> dashboard with statistics cards, timeline chart, filter panel, and per-source summary tables.")
body("Explain: The dashboard renders per-source summaries, repeat visits, frequency buckets, earliest/latest activity, and the SHA-256 block. The timeline chart is rendered client-side with Chart.js from the JSON API (/api/records).")
body("Also explain: time range, earliest/latest, and frequency stats are computed by the analysis engine in forensics.py using the store's joined_history view.")

# Session 6
heading("Session 6 - Evidence Integrity (SHA-256)")
body("1. Open the Evidence page (Evidence tab in the navigation).")
body("2. Observe the SHA-256 hash of the canonical record set and the record count.")
body("3. Also open the manifest showing the original uploaded file, its SHA-256, and the path in uploads/.")
body("Screenshot [06] -> evidence page showing the SHA-256 hash and preservation manifest.")
body("Explain: The evidence integrity mechanism preserves the original uploaded file byte-for-byte in uploads/ and computes a SHA-256 over the canonical visit record set. This allows the forensic examiner to verify that the analysis did not alter the source evidence.")

# Session 7
heading("Session 7 - Search, Filters, and Exports")
body("1. Use the Filter panel to search a domain name, set a start date, and set an end date.")
body("2. The timeline and the tables update to the filtered records in real time.")
body("3. Click the Export buttons: Export CSV, Export PDF, Export JSON.")
body("4. Observe the downloaded files (the CSV/JSON report has the records; the PDF is a formatted report).")
body("Screenshot [07] -> export dialog showing the three export buttons (CSV, PDF, JSON).")
body("Explain: The export functions use the on-screen records only. CSV/JSON/PDF generate from the current filtered state, so the examiner can hand a filtered report to a client or case file.")

# Session 8
heading("Session 8 - Complete Run Summary")
body("Summary of what should be visible at the end:")
body("- Dashboard with statistics cards, timeline chart, and analytics tables (filtered records shown).")
body("- Evidence page with SHA-256 and preservation manifest.")
body("- Exports available as CSV/PDF/JSON for the filtered records.")
body("Points to state to the audience:")
body("- The app is an educational forensic analysis tool only; it never proves criminal activity.")
body("- No personal or private browser history of any individual is included; all test data is synthetic.")
body("- The original uploaded evidence is preserved byte-for-byte in uploads/ (never modified in place).")
body("- All 23 unit tests pass (python -m unittest discover -s tests).")
body("- The app is fully portable on Windows 10/11; requirements.txt, start.bat, and browser_history_forensics.spec are included.")

doc.save(OUT)
print("Saved:", OUT, os.path.getsize(OUT), "bytes")
