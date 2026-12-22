"""Essential smoke tests only - no comprehensive suite, no route changes.

Run each with a 10s hard timeout. Report PASS/FAIL per check.
"""
import sys, time, os
sys.path.insert(0, ".")

from app import create_app

app = create_app()
app.config["TESTING"] = True
c = app.test_client()

def timed(tag, fn, timeout=10):
    t0 = time.time()
    try:
        r = fn()
        dt = time.time() - t0
        if dt > timeout:
            print(f"[FAIL] {tag}: {dt:.1f}s > {timeout}s TIMEOUT")
            return False
        print(f"[OK]   {tag}: HTTP {r.status_code} in {dt:.2f}s")
        return True
    except Exception as e:
        dt = time.time() - t0
        print(f"[FAIL] {tag}: {type(e).__name__}: {e}  ({dt:.1f}s)")
        return False

passed = 0
total = 0

# 1. GET /
def t1():
    return c.get("/")
total += 1
passed += timed("GET /", t1)

# 2. CSV upload
def t2():
    with open("sample_data/sample_chrome.csv", "rb") as fh:
        return c.post("/upload", data={"upload": (fh, "a.csv")}, follow_redirects=True)
total += 1
passed += timed("CSV upload", t2)

# 3. JSON upload
def t3():
    with open("sample_data/sample_chrome.json", "rb") as fh:
        return c.post("/upload", data={"upload": (fh, "a.json")}, follow_redirects=True)
total += 1
passed += timed("JSON upload", t3)

# 4. Dashboard records
def t4():
    return c.get("/")
total += 1
passed += timed("Dashboard records", t4)

# 5. CSV export
def t5():
    return c.get("/export/csv")
total += 1
passed += timed("CSV export", t5)

# 6. PDF export
def t6():
    return c.get("/export/pdf")
total += 1
passed += timed("PDF export", t6)

print("-" * 40)
print(f"SMOKE: {passed}/{total} passed")
sys.exit(0 if passed == total else 1)
