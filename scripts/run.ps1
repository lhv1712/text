$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
uvicorn backend.main:app --host 127.0.0.1 --port 8000