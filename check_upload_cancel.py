import sys, time
sys.path.insert(0, ".")

from app import create_app

app = create_app()
app.config["TESTING"] = True
c = app.test_client()

CSV = "sample_data/sample_chrome.csv"
JSON = "sample_data/sample_chrome.json"

# ---- Upload POST ----
print("START UPLOAD PDF", flush=True)
t0 = time.time()
with open(CSV, "rb") as f:
    r = c.post("/upload", data={"upload": (f, "a.csv")}, follow_redirects=True)
dt = time.time() - t0
print("POST /upload -> HTTP", r.status_code, "in %.2fs" % dt, flush=True)
print("END UPLOAD PDF", flush=True)

# ---- JSON upload ----
print("START UPLOAD JSON", flush=True)
t0 = time.time()
with open(JSON, "rb") as f:
    r = c.post("/upload", data={"upload": (f, "a.json")}, follow_redirects=True)
dt = time.time() - t0
print("POST /upload (json) -> HTTP", r.status_code, "in %.2fs" % dt, flush=True)
print("END UPLOAD JSON", flush=True)

# ---- /import-cancel ----
print("START IMPORT-CANCEL", flush=True)
t0 = time.time()
r = c.get("/import-cancel")
dt = time.time() - t0
print("GET /import-cancel -> HTTP", r.status_code, "in %.2fs" % dt, flush=True)
print("END IMPORT-CANCEL", flush=True)
