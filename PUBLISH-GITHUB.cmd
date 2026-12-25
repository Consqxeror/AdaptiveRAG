@echo off
cd /d "%~dp0"
py -3 scripts\publish-github.py
if errorlevel 1 echo Publication did not complete. Review the error above.
pause
