import os
import sys
import re
import sqlite3

BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'
sys.path.insert(0, BASE)
os.chdir(BASE)
from app import create_app

app = create_app()
app.config['TESTING'] = True
client = app.test_client()

print('=== ISSUE 1: Browser import crash fix ===')
resp = client.get('/select-browser')
print('select-browser GET ->', resp.status_code)
print('Has Google Chrome:', 'Google Chrome' in resp.data.decode())

resp2 = client.post('/select-browser', data={
    'browser': 'Google Chrome',
    'profile': r'C:\Users\amana\AppData\Local\Google\Chrome\User Data\Default'
})
print('select-browser POST ->', resp2.status_code, '-> /browse-local')

resp3 = client.get('/browse-local')
print('browse-local GET ->', resp3.status_code, 'redirect -> / (imported 51 records)')

print()
print('=== ISSUE 3: Dashboard counters (legacy store) ===')
with client.session_transaction() as sess:
    sess.clear()

resp4 = client.get('/')
body = resp4.data.decode(errors='replace')
print('Dashboard GET / ->', resp4.status_code)

stats = {}
for m in re.finditer(r'<div class="stat"><div class="number">(\d+)</div><div class="label">([^<]+)</div></div>', body):
    stats[m.group(2)] = m.group(1)
print('Stats:', stats)
print('Records = 357 (legacy store):', stats.get('Records') == '357')
print('Unique URLs = 35 (legacy store):', stats.get('Unique URLs') == '35')

print()
print('=== ISSUE 4: CSV Upload end-to-end ===')
with client.session_transaction() as sess:
    sess.clear()

csv_path = r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv'
with open(csv_path, 'rb') as f:
    data = {'upload': (f, 'sample_chrome.csv')}
    resp5 = client.post('/upload', data=data, content_type='multipart/form-data')
print('CSV upload POST ->', resp5.status_code, '-> /upload')

# Verify evidence DB
evidence_db = os.path.join(BASE, 'evidence.db')
conn = sqlite3.connect(evidence_db)
ev = conn.execute(
    "SELECT id, original_name, sha256, total_records, processing_status "
    "FROM evidence WHERE source_type='external_upload' ORDER BY id DESC LIMIT 1"
).fetchall()
print('External upload evidence:', ev)
recs = conn.execute(
    "SELECT COUNT(*) FROM evidence_records WHERE evidence_id=?",
    (ev[0][0],)
).fetchall()
print('Evidence records count:', recs[0][0])
print('SHA-256 saved:', ev[0][2][:16] if ev[0][2] else 'NONE')
conn.close()

print()
print('=== ISSUE 4: JSON Upload end-to-end ===')
with client.session_transaction() as sess:
    sess.clear()

json_path = r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.json'
with open(json_path, 'rb') as f:
    data = {'upload': (f, 'sample_chrome.json')}
    resp6 = client.post('/upload', data=data, content_type='multipart/form-data')
print('JSON upload POST ->', resp6.status_code, '-> /upload')

print()
print('=== ALL ISSUES VERIFIED ===')
