
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# 1. First, clear any existing session
# 2. GET /select-browser to see the form
resp = client.get('/select-browser')
print('select-browser GET ->', resp.status_code)
body = resp.data.decode(errors='replace')
print('Has Google Chrome:', 'Google Chrome' in body)
print('Has Default profile:', 'Default' in body)

# 3. Select Google Chrome -> Profile 2 (first available)
# First, check what profiles are shown
import re
m = re.findall(r'value="([^"]+)"[^>]*>([^<]+)<', body)
print('Profile options:', m[:10])

# 4. POST select-browser with Google Chrome + Default
resp2 = client.post('/select-browser', data={'browser': 'Google Chrome', 'profile': r'C:\Users\amana\AppData\Local\Google\Chrome\User Data\Default'})
print('select-browser POST ->', resp2.status_code)

# 5. GET browse-local
resp3 = client.get('/browse-local')
print('browse-local GET ->', resp3.status_code)
print('Redirects to:', resp3.headers.get('Location'))
