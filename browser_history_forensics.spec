# ****************************************************************************
# PyInstaller spec for Browser History Forensics (Windows 10/11)
#
# Build with:
#   python -m PyInstaller browser_history_forensics.spec --noconfirm
#
# Output: a standalone folder (--onefile would wrap everything into a single
# EXE but needs pandas/openpyxl/reportlab open at runtime, so a folder is
# cleaner for a desktop app that reads uploads at runtime).
# ****************************************************************************

# PyInstaller hooks to exclude non-Python build artifacts
# (requirements.txt, start.bat, README.md are NOT needed at runtime)
upx_exclude = []
datas = []  # nothing extra needed at runtime
