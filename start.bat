@echo off
REM Browser History Forensics — Windows launcher.
REM Run this file (double-click) from the project folder.
REM Requires: Python with the packages in requirements.txt.

setlocal

set "APP_DIR=%~dp0"
cd /d "%APP_DIR%"

echo Browser History Forensics is starting...
echo Press Ctrl+C to stop.

REM Prefer the local virtual environment if present.
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" app.py
) else (
    echo.
    echo WARNING: no .venv found — running with system python.
    echo Install the requirements first:  pip install -r requirements.txt
    echo.
    python app.py
)

endlocal
