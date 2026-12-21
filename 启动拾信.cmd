@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\pythonw.exe" (
  echo Run setup.cmd first. See README.md
  pause
  exit /b 1
)
start "" ".venv\Scripts\pythonw.exe" "desktop\receiver.py"
