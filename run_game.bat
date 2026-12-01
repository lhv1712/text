@echo off
setlocal
cd /d "%~dp0"

echo === Thien Ha Kieu Hung ===

where python >nul 2>nul
if errorlevel 1 (
  echo [ERROR] Python not found in PATH.
  pause
  exit /b 1
)

if not exist "frontend\dist\index.html" (
  echo [INFO] Frontend not built. Building...
  where npm >nul 2>nul
  if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Temp\kilo\node\node-v26.13.1-win-x64\npm.cmd" (
      set "PATH=%LOCALAPPDATA%\Temp\kilo\node\node-v26.13.1-win-x64;%PATH%"
    ) else (
      echo [ERROR] npm not found. Install Node.js or build frontend manually.
      pause
      exit /b 1
    )
  )
  pushd frontend
  call npm install
  if errorlevel 1 ( popd & pause & exit /b 1 )
  call npm run build
  if errorlevel 1 ( popd & pause & exit /b 1 )
  popd
)

echo [INFO] Seeding content...
python scripts\seed.py
if errorlevel 1 ( pause & exit /b 1 )

echo [INFO] Starting server at http://127.0.0.1:8000/
start "" http://127.0.0.1:8000/

python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

pause
endlocal