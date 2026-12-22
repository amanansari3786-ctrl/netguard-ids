import sys, time, json
sys.path.insert(0, ".")

from app import create_app

app = create_app()
app.config["TESTING"] = True
c = app.test_client()

print("START GET /api/records", flush=True)
t0 = time.time()
r = c.get("/api/records")
dt = time.time() - t0
print("GET /api/records -> HTTP", r.status_code, "in %.2fs" % dt, flush=True)
print("HEADERS:", dict(r.headers), flush=True)
body = r.get_data(as_text=True)
print("BODY (first 500 chars):", body[:500], flush=True)
try:
    j = r.get_json(silent=True)
    print("JSON keys:", list(j.keys()) if isinstance(j, dict) else type(j), flush=True)
except Exception as e:
    print("JSON parse error:", e, flush=True)
print("END GET /api/records", flush=True)
