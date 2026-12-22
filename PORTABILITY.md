# Browser History Forensics - Windows 10/11 portability guide
#
# Project root: the directory containing app/ (the Flask application package).
# The app is portable: everything is plain-Python + Flask + SQLite. No
# compiled extensions and no C libraries are required.

# 1) Install dependencies on the target laptop (one time):
#       python -m pip install -r requirements.txt
#    (on Python 3.11+, `pip` may be pypy-only on some Windows setups;
#     use `python -m pip` to be safe.)

# 2) Run the app:
#       start.bat                        (double-click, uses .venv if present)
#    or, from a terminal:
#       .venv\Scripts\python.exe app.py
#
#    The app opens on http://127.0.0.1:5000/.
#
# 3) Run the tests:
#       python -m unittest discover -s tests        (or python3 -m unittest ...)

# NOTES
# - The project uses relative paths throughout (PROJECT_ROOT = Path(__file__)
#   parent of app/), so it will run from any drive or folder without edits.
# - The SQLite evidence store (browser_history_store.db) is created
#   automatically on first import. Uploaded original files are preserved
#   byte-for-byte in uploads/.
# - The virtualenv is optional; use start.bat which prefers .venv.
