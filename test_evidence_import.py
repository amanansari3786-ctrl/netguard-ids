import os
import sys
import shutil
import sqlite3
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
import app.core.evidence_repository as er
from app.core.evidence_db import connect, count_evidence_records, get_evidence, get_evidence_records

# Use a UNIQUE temp db (never touch original evidence.db)
tmpdir = tempfile.mkdtemp(prefix='evidence_test_')
tmpdb = os.path.join(tmpdir, 'test_evidence.db')
er._EVIDENCE_DB_OVERRIDE = Path(tmpdb)

try:
    # Init from legacy FIRST
    ids = er.init_evidence_db()
    print('evidence items created:', len(ids))

    # Verify with a FRESH connection
    print('--- verification ---')
    conn = connect(tmpdb)
    print('evidence items:', conn.execute('SELECT COUNT(*) n FROM evidence').fetchone()['n'])
    print('evidence_records:', conn.execute('SELECT COUNT(*) n FROM evidence_records').fetchone()['n'])

    # Sample rows
    sample = conn.execute('SELECT * FROM evidence LIMIT 3').fetchall()
    for row in sample:
        recs = count_evidence_records(row['id'])
        print('  id:', row['id'][:8], 'browser:', row['browser_name'], 'profile:', row['profile_name'], 'records:', recs)

    print('SUCCESS: temp evidence db initialized and verified')
finally:
    shutil.rmtree(tmpdir, ignore_errors=True)
    print('temp db cleaned up')
