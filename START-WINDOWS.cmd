@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -m venv .venv
  if errorlevel 1 goto failed
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
.venv\Scripts\python.exe start.py --check
if errorlevel 1 goto failed
echo Open http://127.0.0.1:8000 in your browser after the server starts.
.venv\Scripts\python.exe start.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Setup failed. See README.md or rerun scripts\setup.ps1 from PowerShell.
pause
exit /b 1
