"""One-off: add hidden CSRF input to every POST form in templates."""
from pathlib import Path
import re

root = Path(__file__).resolve().parent / "app" / "templates"
for p in sorted(root.glob("*.html")):
    text = p.read_text(encoding="utf-8")
    if 'name="csrf_token"' in text:
        continue

    def repl(m):
        tag = m.group(0)
        if "POST" not in tag:
            return tag
        return tag + '\n    <input type="hidden" name="csrf_token" value="{{ csrf_token }}">'

    new = re.sub(r"<form\b[^>]*>", repl, text)
    if new != text:
        p.write_text(new, encoding="utf-8")
        print("patched", p.name)
