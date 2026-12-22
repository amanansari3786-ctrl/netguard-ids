
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

resp = client.get('/')
body = resp.data.decode(errors='replace')
# Extract all stat numbers
import re
print('=== Dashboard stats ===')
# Find all stat rows
for m in re.finditer(r'<div class="stat"><div class="number">(\d+)</div><div class="label">([^<]+)</div></div>', body):
    print(f'  {m.group(2)}: {m.group(1)}')
print('=== End ===')
