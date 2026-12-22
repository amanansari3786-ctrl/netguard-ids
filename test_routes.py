import os, sys, traceback
os.chdir(r"C:\Users\amana\Browser-History-Forensics-WORK")
sys.path.insert(0, ".")
os.environ.setdefault("FLASK_ENV", "production")
try:
    from app import create_app
    app = create_app()
    app.config["TESTING"] = True
    client = app.test_client()
    routes = [
        "/", "/select-browser", "/browse-local", "/upload", "/evidence",
        "/evidence/999999", "/investigate", "/timeline", "/reports/pdf",
        "/reports/csv", "/api/records", "/settings", "/evidence/preserve",
    ]
    for r in routes:
        try:
            resp = client.get(r)
            status = resp.status_code
        except Exception as e:
            status = f"EXC:{type(e).__name__}:{e}"
        print(f"GET {r:35s} -> {status}")
    print("--- POST /upload (test csv) ---")
    try:
        with open("sample_data/sample_chrome.csv", "rb") as f:
            data = {"upload": (f, "sample_chrome.csv")}
            resp = client.post("/upload", data=data, content_type="multipart/form-data")
            print("POST /upload csv ->", resp.status_code)
    except Exception:
        traceback.print_exc()
    print("--- POST /upload (test json) ---")
    try:
        with open("sample_data/sample_chrome.json", "rb") as f:
            data = {"upload": (f, "sample_chrome.json")}
            resp = client.post("/upload", data=data, content_type="multipart/form-data")
            print("POST /upload json ->", resp.status_code)
    except Exception:
        traceback.print_exc()
except Exception:
    traceback.print_exc()
