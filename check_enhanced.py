
import os, sys
sys.path.insert(0, '.')
from app.core.upload import enhanced_load_file

# Test with relative path (as Flask upload would pass it)
result = enhanced_load_file('sample_data/sample_chrome.csv')
print('Relative path result:')
print('  records count:', len(result.records))
print('  file_sha256:', result.file_sha256)
print('  total_records:', result.total_records)
print('  errors:', result.errors)
print('  first record:', result.records[0] if result.records else None)
