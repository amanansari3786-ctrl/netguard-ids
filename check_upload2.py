
import os, sys
sys.path.insert(0, '.')
from app.core.upload import enhanced_load_file, load_file, detect_format

# Load the sample CSV explicitly
result = enhanced_load_file(r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv')
print('Enhanced load result:')
print('  records count:', len(result.records))
print('  file_sha256:', result.file_sha256[:16] if result.file_sha256 else 'none')
print('  total_records:', result.total_records)
print('  browser_hint:', result.browser_hint)
print('  parsing_errors:', result.parsing_errors[:5] if result.parsing_errors else 'none')
print('  errors:', result.errors[:5] if result.errors else 'none')
print('  first 3 records:', result.records[:3])

# Load via load_file (the standalone function)
result2 = load_file(r'C:\Users\amana\Browser-History-Forensics-WORK\sample_data\sample_chrome.csv')
print('Load file result:')
print('  records count:', len(result2.records))
print('  total_records:', result2.total_records)
print('  first 3 records:', result2.records[:3])
