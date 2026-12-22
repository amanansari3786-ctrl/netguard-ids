# Browser History Forensics - one-line installer (Windows 10/11)
# Run from the GitHub README one-liner:
#   powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/amanansari3786-ctrl/Browser-History-Forensics-WORK/main/install.ps1 | iex"
#
# Or locally:  right-click install.bat -> Run as administrator is NOT needed.
# Nothing in the existing project is modified: source is downloaded from GitHub
# into %LOCALAPPDATA%\BrowserHistoryForensics and a virtualenv is created there.

$ErrorActionPreference = 'Stop'

# ---- Change ONLY these two lines if your GitHub repo name / branch differs ----
$Repo   = 'amanansari3786-ctrl/Browser-History-Forensics-WORK'
$Branch = 'main'
# -----------------------------------------------------------------------------

$AppName    = 'Browser History Forensics'
$InstallDir = Join-Path $env:LOCALAPPDATA 'BrowserHistoryForensics'
$ZipPath    = Join-Path $env:TEMP 'bhf-setup.zip'
$ExtractDir = Join-Path $env:TEMP 'bhf-setup-extract'

function Step([string]$msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }
function Fail([string]$msg) { Write-Host "`nERROR: $msg" -ForegroundColor Red; exit 1 }

# ---------------------------------------------------------------- 1. Python
Step 'Checking for Python 3.10+ ...'

$pyExe = $null
foreach ($name in @('py', 'python', 'python3')) {
    $cmd = Get-Command $name -ErrorAction SilentlyContinue
    if ($null -ne $cmd) {
        try {
            $out = & $cmd.Source --version 2>&1 | Out-String
            if ($out -match '3\.(1[0-9]|[0-9])') { $pyExe = $cmd.Source; break }
        } catch { }
    }
}

if ($null -eq $pyExe) {
    Step 'Python not found - installing Python 3.11 silently via winget ...'
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($null -eq $winget) { Fail 'winget missing. Install Python 3.11 from https://www.python.org/downloads/ then re-run this command.' }
    winget install -e --id Python.Python.3.11 --scope user --accept-package-agreements --accept-source-agreements --silent
    $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' + [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($null -ne $cmd) { $pyExe = $cmd.Source }
}

if ($null -eq $pyExe) { Fail 'Python still not found. Install Python 3.11 from python.org and re-run.' }
Write-Host "Using Python: $pyExe"

# ------------------------------------------------------------- 2. Get source
Step "Downloading $AppName from GitHub ..."
$zipUrl = "https://github.com/$Repo/archive/refs/heads/$Branch.zip"
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $zipUrl -OutFile $ZipPath -UseBasicParsing
} catch { Fail "Download failed: $($_.Exception.Message)" }

if (Test-Path $ExtractDir) { Remove-Item $ExtractDir -Recurse -Force }
try { Expand-Archive -Path $ZipPath -DestinationPath $ExtractDir -Force }
catch { Fail "Extract failed: $($_.Exception.Message)" }

$inner = Get-ChildItem -Path $ExtractDir -Directory | Select-Object -First 1
if ($null -eq $inner) { Fail 'Downloaded archive has no project folder.' }
if (-not (Test-Path (Join-Path $inner.FullName 'app.py'))) { Fail 'Downloaded archive is not the forensics project.' }

# Copy over existing install WITHOUT deleting evidence.db / uploads / auth.json
Step "Installing to $InstallDir ..."
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
Copy-Item -Path (Join-Path $inner.FullName '*') -Destination $InstallDir -Recurse -Force

# ------------------------------------------------------------- 3. Virtualenv
$VenvDir  = Join-Path $InstallDir '.venv'
$VenvPy   = Join-Path $VenvDir 'Scripts\python.exe'
$VenvPyW  = Join-Path $VenvDir 'Scripts\pythonw.exe'
if (-not (Test-Path $VenvPy)) {
    Step 'Creating virtual environment ...'
    & $pyExe -m venv $VenvDir
    if (-not (Test-Path $VenvPy)) { Fail 'venv creation failed.' }
}

Step 'Installing dependencies (Flask, pandas, openpyxl, reportlab) ...'
& $VenvPy -m pip install --disable-pip-version-check --quiet -r (Join-Path $InstallDir 'requirements.txt')
if ($LASTEXITCODE -ne 0) { Fail 'pip install failed. Check your internet connection.' }

# ------------------------------------------------------------- 4. Shortcut
Step 'Creating Desktop shortcut ...'
$desktop = [Environment]::GetFolderPath('Desktop')
$linkPath = Join-Path $desktop "$AppName.lnk"
try {
    $shell = New-Object -ComObject WScript.Shell
    $link  = $shell.CreateShortcut($linkPath)
    if (Test-Path $VenvPyW) { $link.TargetPath = $VenvPyW } else { $link.TargetPath = $VenvPy }
    $link.Arguments = '"' + (Join-Path $InstallDir 'app.py') + '"'
    $link.WorkingDirectory = $InstallDir
    $link.Description = "$AppName - local forensic analysis tool"
    $link.Save()
} catch { Write-Host "Warning: shortcut could not be created: $($_.Exception.Message)" -ForegroundColor Yellow }

# ------------------------------------------------------------- 5. Cleanup
Remove-Item $ZipPath -ErrorAction SilentlyContinue
Remove-Item $ExtractDir -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "`nDONE." -ForegroundColor Green
Write-Host "Installed at : $InstallDir"
Write-Host "Desktop icon : $linkPath"
Write-Host "Opening     : http://127.0.0.1:5000" 
Write-Host "`nFirst run: open the URL and create your password at /setup`n"

# Start the app in its own window, then open the browser.
try {
    Start-Process -FilePath $VenvPy -ArgumentList ('"' + (Join-Path $InstallDir 'app.py') + '"') -WorkingDirectory $InstallDir
    Start-Process 'http://127.0.0.1:5000'
} catch { Write-Host "Could not auto-start; double-click the Desktop shortcut." -ForegroundColor Yellow }
