import sqlite3

conn = sqlite3.connect(r'C:\Users\amana\Browser-History-Forensics-WORK\evidence.db')
print('=== evidence.db ===')
print('evidence rows:', conn.execute('SELECT COUNT(*) FROM evidence').fetchone()[0])
print('evidence_records rows:', conn.execute('SELECT COUNT(*) FROM evidence_records').fetchone()[0])
print('--- sources ---')
for r in conn.execute('SELECT source_type, browser_name, profile_name, total_records, processing_status FROM evidence ORDER BY id').fetchall():
    print(' ', r)
print('--- evidence_records sample ---')
for r in conn.execute('SELECT * FROM evidence_records LIMIT 5').fetchall():
    print(' ', r)
conn.close()
