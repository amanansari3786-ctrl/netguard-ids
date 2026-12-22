# One-line installer (Windows 10/11)

Copy the line below, paste it into **PowerShell** (Win+R → `powershell` → Enter) and press Enter.
It downloads the project from GitHub, installs Python (if missing), creates a virtualenv,
installs dependencies, adds a Desktop shortcut, and launches the app.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/amanansari3786-ctrl/Browser-History-Forensics-WORK/main/install.ps1 | iex"
```

Then open **http://127.0.0.1:5000** and create your password at `/setup` on first run.

## Change the repo / branch

Edit the first two variables in `install.ps1`:

```powershell
$Repo   = 'amanansari3786-ctrl/Browser-History-Forensics-WORK'
$Branch = 'main'
```

If your default branch is `master`, change `main` to `master`.

## What it does

1. Finds Python 3.10+ on PATH; if absent, installs Python 3.11 via `winget` (user scope, no admin needed).
2. Downloads `https://github.com/$Repo/archive/refs/heads/$Branch.zip`.
3. Extracts into `%LOCALAPPDATA%\BrowserHistoryForensics`.
4. Creates `.venv` there and installs `requirements.txt` (Flask, pandas, openpyxl, reportlab).
5. Creates a Desktop shortcut `Browser History Forensics.lnk`.
6. Starts the app and opens the browser.

## Run from a local copy (offline)

If you already have this folder, just double-click `install.bat`. It runs the same installer.

## Notes

- The one-liner touches only `%LOCALAPPDATA%\BrowserHistoryForensics` — your source project is never changed.
- Re-running the installer updates source files but preserves `evidence.db`, `uploads/` and `auth.json` (your password and evidence survive).
