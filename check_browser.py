
import os, sys
sys.path.insert(0, '.')
from app.core.browser_manager import BrowserManager
from app.browser_detection import get_chrome_profile_paths

# Get Chrome profile paths directly
profiles = get_chrome_profile_paths()
print('get_chrome_profile_paths():', profiles)

# Verify the specific path mentioned
p = r'C:\Users\amana\AppData\Local\Google\Chrome\User Data\Default'
print('Path exists:', os.path.isfile(os.path.join(p, 'History')))
print('History size:', os.path.getsize(os.path.join(p, 'History')))

# Test BrowserManager.detect_all()
manager = BrowserManager()
installed = manager.detect_all()
print('Installed browsers:')
for b in installed:
    print(f'  {b.name}: profiles={b.profile_paths}, valid={b.is_valid()}')
