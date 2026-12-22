
import os, sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.config['TESTING'] = True
client = app.test_client()

# Check the sample CSV
with open(r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv', 'rb') as f:
    data = f.read()
print('CSV content:')
print(data.decode(errors='replace'))
print('---')
print('Lines:', data.decode().count('\n'))
