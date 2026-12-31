@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>&1
  if errorlevel 1 (
    python -m venv .venv
  ) else (
    py -3 -m venv .venv
  )
  if errorlevel 1 goto fail
)
if not exist ".venv\market-ready" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt keyring || goto fail
  ".venv\Scripts\python.exe" -m playwright install chromium || goto fail
  echo Installed > ".venv\market-ready"
)
".venv\Scripts\python.exe" windows_market.py %*
if errorlevel 1 goto fail
exit /b 0
:fail
echo Collection stopped. Read the message above. The last complete scan is preserved.
if /i not "%~1"=="scheduled" pause
exit /b 1
