# Build dist\dashterm.exe. Run from the repository root in PowerShell:
#   .\scripts\build.ps1
$ErrorActionPreference = "Stop"

python -m pip install -e ".[build]"
python -m PyInstaller --noconfirm dashterm.spec

Write-Host "Built dist\dashterm.exe"
