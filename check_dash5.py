
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

resp = client.get('/')
body = resp.data.decode(errors='replace')
# Find the summary section
start = body.find('<div class="stat-row">')
end = body.find('</div>', start)
if end < 0: end = start + 2000
print('=== SUMMARY SECTION ===')
print(body[start:start+1500])
print('=== END ===')
