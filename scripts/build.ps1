$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $root "frontend")
npm install
npm run build
Set-Location $root
python -m compileall backend
python -m pytest
Write-Host "Build complete."