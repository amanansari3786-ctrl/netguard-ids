import os, sys
# Use absolute paths to avoid any chdir issues
BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'
sys.path.insert(0, BASE)
os.chdir(BASE)
os.environ['PYTHONPATH'] = BASE

from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# GET /  (dashboard, no selection, no upload)
resp = client.get('/')
print('Dashboard GET / ->', resp.status_code)
body = resp.data.decode(errors='replace')
print('Body preview:')
print(body[:2500])
