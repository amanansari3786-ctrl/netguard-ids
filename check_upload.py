
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# 1. Upload CSV via browser (multipart)
# Use the sample CSV
csv_path = r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv'
with open(csv_path, 'rb') as f:
    data = {'upload': (f, 'sample_chrome.csv')}
    resp = client.post('/upload', data=data, content_type='multipart/form-data')
print('CSV upload POST ->', resp.status_code, 'redirect to', resp.headers.get('Location'))

# 2. Dashboard now shows upload records
resp2 = client.get('/')
body = resp2.data.decode(errors='replace')
print('Dashboard GET / ->', resp2.status_code)

import re
print('=== Dashboard stats after CSV upload ===')
for m in re.finditer(r'<div class="stat"><div class="number">(\d+)</div><div class="label">([^<]+)</div></div>', body):
    print(f'  {m.group(2)}: {m.group(1)}')
print('=== End ===')
