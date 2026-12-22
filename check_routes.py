import os

BASE = r'C:\Users\amana\Browser-History-Forensics-WORK'
path = os.path.join(BASE, 'app', 'routes.py')
print('routes.py exists:', os.path.exists(path))

# Read the file
with open(path, 'r') as f:
    content = f.read()

# Find the exact upload block
old = """                        # Enhanced parse
                        upload_res = enhanced_load_file(filename)"""
new = """                        # Enhanced parse of the saved file
                        upload_res = enhanced_load_file(dest)"""

if old in content:
    content = content.replace(old, new)
    with open(path, 'w') as f:
        f.write(content)
    print("FIXED upload flow: enhanced_load_file now receives dest (full path)")
else:
    print("BLOCK NOT FOUND")
    idx = content.find('upload_res = enhanced_load_file')
    if idx >= 0:
        print("Context around upload_res:")
        print(content[idx-300:idx+300])
