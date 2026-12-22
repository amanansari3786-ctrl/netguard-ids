
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# First, check the session before upload
resp = client.get('/')
print('Session data (pre-upload):', dict(client.session_transaction()))

# Upload CSV via browser (multipart)
csv_path = r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv'
with open(csv_path, 'rb') as f:
    data = {'upload': (f, 'sample_chrome.csv')}
    resp = client.post('/upload', data=data, content_type='multipart/form-data')
print('CSV upload POST ->', resp.status_code, 'redirect to', resp.headers.get('Location'))

# Check the session after upload
print('Session data (post-upload):', dict(client.session_transaction()))

# Dashboard now shows upload records
resp2 = client.get('/')
body = resp2.data.decode(errors='replace')
print('Dashboard GET / ->', resp2.status_code)
print('--- Search for "Sessions" in session data ---')
print('--- End ---')
