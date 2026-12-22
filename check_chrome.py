
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# 1. Select Google Chrome -> Default
client.post('/select-browser', data={'browser': 'Google Chrome', 'profile': r'C:\Users\amana\AppData\Local\Google\Chrome\User Data\Default'})
# 2. browse-local
resp = client.get('/browse-local')
print('browse-local GET ->', resp.status_code, '-> redirect to', resp.headers.get('Location'))

# 3. Dashboard now shows real import records
resp2 = client.get('/')
body = resp2.data.decode(errors='replace')
print('Dashboard GET / ->', resp2.status_code)

import re
print('=== Dashboard stats after Chrome import ===')
for m in re.finditer(r'<div class="stat"><div class="number">(\d+)</div><div class="label">([^<]+)</div></div>', body):
    print(f'  {m.group(2)}: {m.group(1)}')
print('=== End ===')
