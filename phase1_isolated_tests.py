"""Isolated API-level tests — all writes go to FORENSICS_TEST_DB / FORENSICS_UPLOAD_DIR."""
import os
import sys
from io import BytesIO
from pathlib import Path

from app import create_app

TDIR = Path(__file__).resolve().parent / "testdata"
assert os.environ.get("FORENSICS_TEST_DB") and os.environ.get("FORENSICS_UPLOAD_DIR"), \
    "Refusing to run: test isolation env vars not set"

app = create_app()
app.config["TESTING"] = True
client = app.test_client()
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (" :: " + detail if detail else ""))


# login guard + wrong password + correct login
check("guest redirected", client.get("/").status_code == 302)
check("wrong password", b"Invalid username" in client.post(
    "/login", data={"username": os.environ.get("FORENSICS_USERNAME", "admin"), "password": "no"}).data)
r = client.post("/login", data={"username": os.environ.get("FORENSICS_USERNAME", "admin"), "password": os.environ.get("FORENSICS_PASSWORD", "TestPass123")},
                follow_redirects=True)
check("login OK", r.status_code == 200)

# same-name upload twice — into ISOLATED upload folder
data = (TDIR / "uploads" / "sample_chrome.csv").read_bytes()
before = len(list((TDIR / "uploads").glob("*")))
client.post("/", data={"upload": (BytesIO(data), "sample_chrome.csv")},
            content_type="multipart/form-data", follow_redirects=True)
r = client.post("/", data={"upload": (BytesIO(data), "sample_chrome.csv")},
                content_type="multipart/form-data", follow_redirects=True)
after = len(list((TDIR / "uploads").glob("*")))
check("same-name upload x2 distinct files", after - before == 2, f"{before}->{after}")
check("duplicate flagged", b"DUPLICATE" in r.data)

# inclusive date filter
client.get("/clear", follow_redirects=True)
r = client.get("/?start=2026-11-10&end=2026-11-10")
check("inclusive date filter page", r.status_code == 200)

# analysis_sessions in TEST DB only
from app.core import analysis_sessions
check("analysis_sessions path isolated", str(TDIR / "test_evidence.db") == str(analysis_sessions.DB_PATH))
token = analysis_sessions.put_records([{"url": "https://x.com", "timestamp": "2026-11-10 09:00:00"}], {"x": 1})
check("analysis_sessions roundtrip", len(analysis_sessions.get_records(token)) == 1)
check("real DB record count unchanged", __import__("sqlite3").connect(
    Path(__file__).resolve().parent / "evidence.db").execute(
    "select count(*) from evidence").fetchone()[0] == 210)

failed = sum(1 for _, ok in results if not ok)
print(f"\nTOTAL {len(results)} | PASSED {len(results)-failed} | FAILED {failed}")
sys.exit(1 if failed else 0)
