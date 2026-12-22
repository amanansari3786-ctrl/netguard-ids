
import os, sys
sys.path.insert(0, '.')
from app.browser_detection import get_firefox_profile_paths, get_edge_profile_paths

# Firefox profiles (standard path)
ff = get_firefox_profile_paths()
print('get_firefox_profile_paths():', ff)

# Edge profiles
edge = get_edge_profile_paths()
print('get_edge_profile_paths():', edge)

# Check the Packages Firefox location
base = r'C:\Users\amana\AppData\Local\Packages'
for entry in os.listdir(base):
    if 'Firefox' in entry or 'firefox' in entry:
        print('Found Firefox package:', os.path.join(base, entry))
        full = os.path.join(base, entry, 'LocalState', ' histories') if False else None
        # Check for places.sqlite
        for root, dirs, files in os.walk(os.path.join(base, entry), topdown=True):
            if 'places.sqlite' in files:
                print('  Found places.sqlite:', os.path.join(root, 'places.sqlite'))
