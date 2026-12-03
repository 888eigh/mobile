$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

Write-Host '[1/4] Checking Python...'
$python = Get-Command py -ErrorAction SilentlyContinue
if (-not $python) { throw 'Python Launcher (py.exe) was not found. Install Python 3.10+ and enable the launcher.' }

Write-Host '[2/4] Creating build environment...'
if (-not (Test-Path '.venv')) { py -3 -m venv .venv }
$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'

Write-Host '[3/4] Installing dependencies...'
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip upgrade failed.' }
& $venvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Installing project dependencies failed.' }

Write-Host '[4/4] Packaging one-file Windows executable...'
& $venvPython -m PyInstaller --noconfirm --clean --onefile --windowed --name ZeroTierMessageWall `
  --add-data 'templates;templates' `
  --add-data 'static;static' `
  --hidden-import engineio.async_drivers.threading `
  --hidden-import pythoncom `
  --hidden-import pywintypes `
  --hidden-import win32timezone `
  --hidden-import win32com.client `
  --collect-submodules apscheduler `
  --collect-submodules engineio `
  --collect-submodules psutil `
  --collect-submodules pystray `
  --collect-submodules engineio `
  desktop.py
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller failed.' }

Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'install.ps1') -Destination 'dist\install.ps1' -Force
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'uninstall.ps1') -Destination 'dist\uninstall.ps1' -Force
Write-Host ''
Write-Host 'Build complete: dist\ZeroTierMessageWall.exe' -ForegroundColor Green
Write-Host 'To install to Program Files, run install.bat from the repository root.'
Write-Host 'First launch asks you to create an access password; data is stored under %APPDATA%\ZeroTierMessageWall.'
