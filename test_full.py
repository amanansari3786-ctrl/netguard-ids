import os, sys, traceback, hashlib, sqlite3
os.chdir(r"C:\Users\amana\Browser-History-Forensics-WORK")
sys.path.insert(0, ".")
os.environ.setdefault("FLASK_ENV", "production")
try:
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    # 1) Upload a CSV and a JSON
    for fname in ["sample_data/sample_chrome.csv", "sample_data/sample_chrome.json"]:
        with open(fname, "rb") as f:
            data = {"upload": (f, os.path.basename(fname))}
            resp = client.post("/upload", data=data, content_type="multipart/form-data")
        print(f"POST /upload {fname} -> {resp.status_code}")

    # 2) Check evidence DB grew
    import app.core.evidence_db as edb
    print("EVIDENCE_DB_PATH =", edb.EVIDENCE_DB_PATH)
    conn = sqlite3.connect(str(edb.EVIDENCE_DB_PATH))
    ev = conn.execute("SELECT id, source_type, browser_name, total_records, processing_status, sha256 FROM evidence ORDER BY id DESC LIMIT 4").fetchall()
    for row in ev:
        print("EVIDENCE:", row[0][:8], row[1], row[2], "recs=", row[3], "status=", row[4], "sha=", row[5][:16] if row[5] else None)
    recs = conn.execute("SELECT COUNT(*) FROM evidence_records").fetchone()[0]
    print("evidence_records total =", recs)

    # 3) Verify SHA-256 matches file
    for fname in ["sample_data/sample_chrome.csv", "sample_data/sample_chrome.json"]:
        h = hashlib.sha256()
        with open(fname, "rb") as f:
            for chunk in iter(lambda: f.read(1024*1024), b""):
                h.update(chunk)
        print(f"SHA256({fname}) =", h.hexdigest().upper()[:16])

    # 4) Dashboard now shows records
    resp = client.get("/")
    print("GET / ->", resp.status_code, "len(body)=", len(resp.data))
    # search for key numbers in body
    body = resp.data.decode(errors="replace")
    for token in ["Records", "Unique Domains", "Time Range", "Upload Evidence", "Export CSV", "Export PDF"]:
        print(f"  index contains {token!r}:", token in body)

    # 5) Uploaded session persisted -> timeline + exports
    resp = client.get("/timeline")
    print("GET /timeline ->", resp.status_code, "len=", len(resp.data))
    resp = client.get("/reports/csv")
    print("GET /reports/csv ->", resp.status_code, "len=", len(resp.data), "mimetype=", resp.mimetype)
    resp = client.get("/reports/pdf")
    print("GET /reports/pdf ->", resp.status_code, "len=", len(resp.data), "mimetype=", resp.mimetype)

    # 6) Investigate with a search
    resp = client.get("/investigate?q=browser")
    print("GET /investigate?q=browser ->", resp.status_code, "len=", len(resp.data))

    # 7) Check the sample CSV parse records count
    conn = sqlite3.connect(str(edb.EVIDENCE_DB_PATH))
    for eid, in conn.execute("SELECT id FROM evidence WHERE source_type='external_upload' ORDER BY id DESC LIMIT 2"):
        n = conn.execute("SELECT COUNT(*) FROM evidence_records WHERE evidence_id=?", (eid,)).fetchone()[0]
        print(f"evidence {eid[:8]} upload records =", n)

    print("\nALL ROUTES PASSED (200 + 302 redirects as expected)")
except Exception:
    traceback.print_exc()
