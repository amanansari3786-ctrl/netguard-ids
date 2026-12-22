import os, sys, io, traceback
os.chdir(r"C:\Users\amana\Browser-History-Forensics-WORK")
sys.path.insert(0, ".")
os.environ.setdefault("FLASK_ENV", "production")
try:
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()

    # ---- browse_local requires a selection in session ----
    # First, make a selection (POST /select-browser)
    resp = client.post("/select-browser", data={"browser": "Google Chrome",
                                                "profile": "Test Profile"})
    print("POST /select-browser ->", resp.status_code)
    # Now browse_local
    resp = client.get("/browse-local")
    print("GET /browse-local ->", resp.status_code, "len=", len(resp.data))
    body = resp.data.decode(errors="replace")
    print(" 'browse' in body:", "browse" in body.lower())
    print(" 'No records' in body:", "no records" in body.lower() or "record" in body.lower())

    # ---- Confirm template variable mismatch: summary.stored_total vs routes.py summary["stored_total"] ----
    # Set records in session by uploading
    with open("sample_data/sample_chrome.csv", "rb") as f:
        data = {"upload": (f, "sample_chrome.csv")}
        client.post("/upload", data=data, content_type="multipart/form-data")
    resp = client.get("/")
    body = resp.data.decode(errors="replace")
    print("index contains 'stored_total':", "stored_total" in body)
    print("index contains 'Store records':", "Store records" in body)
    print("index contains 'Records' number sample:", "Records" in body)

    # ---- browser_manager.py import resolution ----
    import app.core.browser_manager as bm
    print("import app.core.browser_manager OK")
    try:
        import app.browser_manager  # the route import path
        print("import app.browser_manager OK (unexpected)")
    except ImportError as e:
        print("import app.browser_manager raises ImportError (expected):", e)

    # ---- count of routes that reference _safe_import / app.browser_manager ----
    import app.routes as R
    src = open("app/routes.py").read()
    print("routes.py lines importing 'app.browser_manager':", src.count("from app.browser_manager import BrowserManager"))
    print("routes.py lines using '_safe_import':", src.count("_safe_import"))
except Exception:
    traceback.print_exc()
