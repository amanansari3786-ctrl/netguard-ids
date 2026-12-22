
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

resp = client.get('/')
body = resp.data.decode(errors='replace')
# Find the stat numbers
import re
# Look for the stat numbers in the summary cards
print('--- Searching for stat numbers ---')
for pat in [r'Records', r'Unique Domains', r'Store records', r'Unique URLs', r'Event count', r'Time Range']:
    # find context
    idx = body.find(pat)
    if idx >= 0:
        print(pat, '->', body[idx:idx+80].replace('\n',' '))
print('--- Full summary section ---')
start = body.find('<div class="stat-row">')
if start >= 0:
    end = body.find('</div>', start)
    print(body[start:end+6])
