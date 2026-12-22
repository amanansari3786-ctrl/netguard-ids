import sqlite3, os

BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'
path = os.path.join(BASE, 'browser_history_store.db')
print('=== browser_history_store.db (legacy unified store) ===')
conn = sqlite3.connect(path)
print('urls:', conn.execute('SELECT COUNT(*) FROM urls').fetchone()[0])
print('visits:', conn.execute('SELECT COUNT(*) FROM visits').fetchone()[0])
print('--- urls sample ---')
for r in conn.execute('SELECT id, url FROM urls LIMIT 5').fetchall():
    print(' ', r[0], r[1][:60])
print('--- visits sample ---')
for r in conn.execute('SELECT id, url_id, visit_time, domain FROM visits LIMIT 5').fetchall():
    print(' ', r)
conn.close()
