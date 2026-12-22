"""Start fixed app on fresh port 5051 (avoid stale server on 5040)."""
from pathlib import Path
import os

root = Path(__file__).resolve().parent
os.chdir(root)
key_file = root / ".secret_key"
if not os.environ.get("FORENSICS_SECRET_KEY"):
    if not key_file.exists():
        import secrets
        key_file.write_text(secrets.token_hex(32), encoding="utf-8")
    os.environ["FORENSICS_SECRET_KEY"] = key_file.read_text(encoding="utf-8").strip()

from app import create_app
app = create_app()
print("Starting FIXED build on http://127.0.0.1:5051", flush=True)
app.run(debug=False, host="127.0.0.1", port=5051)
