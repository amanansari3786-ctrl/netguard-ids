# Browser History Forensics — Timeline Generator
#
# Run with the project virtual environment:
#   .venv\Scripts\python.exe app.py
#
# Then open http://127.0.0.1:5000 in your browser.

from pathlib import Path
from app import create_app

# Persistent secret key: generated once in a gitignored local file and reused on
# every start, so logins/sessions survive restarts and "just work" tomorrow.
_key_file = Path(__file__).resolve().parent / ".secret_key"
import os
if not os.environ.get("FORENSICS_SECRET_KEY"):
    if not _key_file.exists():
        import secrets
        _key_file.write_text(secrets.token_hex(32), encoding="utf-8")
    os.environ["FORENSICS_SECRET_KEY"] = _key_file.read_text(encoding="utf-8").strip()

app = create_app()

if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)
