import os
BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'
path = os.path.join(BASE, 'app', 'core', 'routes.py')
print('Path:', os.path.abspath(path))
print('Exists:', os.path.exists(path))
print('List app dir:')
try:
    for f in os.listdir(os.path.join(BASE, 'app')):
        print('  ', f)
except Exception as e:
    print('  Error:', e)
