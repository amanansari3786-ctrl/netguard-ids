import sqlite3
import os

BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'

# 1. browser_history_store.db (legacy unified store)
path = os.path.join(BASE, 'browser_history_store.db')
conn = sqlite3.connect(path)
print('=== browser_history_store.db (legacy unified store) ===')
print('urls:', conn.execute('SELECT COUNT(*) FROM urls').fetchone()[0])
print('visits:', conn.execute('SELECT COUNT(*) FROM visits').fetchone()[0])
print('--- urls (all) ---')
for r in conn.execute('SELECT id, url, title FROM urls'):
    print(' ', r[0], r[1][:60])
print('--- visits (first 10) ---')
for r in conn.execute('SELECT id, url_id, visit_time, domain FROM visits LIMIT 10'):
    print(' ', r)
conn.close()
