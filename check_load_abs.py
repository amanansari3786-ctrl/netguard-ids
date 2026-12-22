
import os, sys
sys.path.insert(0, '.')
from app.core.upload import load_file

# Load the sample CSV with absolute path
result = load_file(r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv')
print('Absolute path load_file result:')
print('  records count:', len(result.records))
print('  file_sha256:', result.file_sha256[:16] if result.file_sha256 else 'none')
print('  total_records:', result.total_records)
print('  first 2 records:', result.records[:2])
