import os
import sys

# Use the venv python to run this
BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'

print('=== ISSUE 1: Browser import crash fix ===')
# Test select-browser
import subprocess
result = subprocess.run(
    [r'C:\Users\amana\Browser-History-Forensics-WORK\.venv\Scripts\python.exe', '-c', '''
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# Test select-browser
resp = client.get('/select-browser')
print('select-browser GET ->', resp.status_code)
print('Has Google Chrome:', 'Google Chrome' in resp.data.decode())

# Test browse-local with Chrome profile (Issue 1: app.browser_manager -> app.core.browser_manager)
resp2 = client.post('/select-browser', data={
    'browser': 'Google Chrome',
    'profile': r'C:\\Users\\amana\\AppData\\Local\\Google\\Chrome\\User Data\\Default'
})
print('select-browser POST ->', resp2.status_code, 'redirect ->', resp2.headers.get('Location'))

resp3 = client.get('/browse-local')
print('browse-local GET ->', resp3.status_code, 'redirect ->', resp3.headers.get('Location'))
'''],
    capture_output=True, text=True, cwd=BASE
)
print('STDOUT:', result.stdout)
print('STDERR:', result.stderr)

print()
print('=== ISSUE 3: Dashboard counters (legacy store) ===')
result = subprocess.run(
    [r'C:\Users\amana\Browser-History-Forensics-WORK\.venv\Scripts\python.exe', '-c', '''
import os, sys, re
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# Clear session
with client.session_transaction() as sess:
    sess.clear()

# Dashboard counters (legacy store)
resp = client.get('/')
body = resp.data.decode(errors='replace')
print('Dashboard GET / ->', resp.status_code)
stats = {}
for m in re.finditer(r'<div class="stat"><div class="number">(\d+)</div><div class="label">([^<]+)</div></div>', body):
    stats[m.group(2)] = m.group(1)
print('Stats:', stats)
print('Records = 357 (legacy store):', stats.get('Records') == '357')
print('Unique URLs = 35 (legacy store):', stats.get('Unique URLs') == '35')
'''],
    capture_output=True, text=True, cwd=BASE
)
print('STDOUT:', result.stdout)
print('STDERR:', result.stderr)
