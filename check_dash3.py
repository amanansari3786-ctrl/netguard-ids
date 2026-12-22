
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

resp = client.get('/')
print('Dashboard GET / ->', resp.status_code)
body = resp.data.decode(errors='replace')
print('--- Body (first 3000 chars) ---')
print(body[:3000])
