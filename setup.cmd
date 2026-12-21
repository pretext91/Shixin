@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  python -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -c "import sys,platform;sys.exit(not (sys.platform == 'win32' and sys.maxsize > 2**32 and platform.machine().lower() in ('amd64','x86_64') and (3,11) <= sys.version_info[:2] <= (3,13)))"
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --require-hashes --only-binary=:all: -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto failed
echo Shixin is ready. Run the launcher in this folder.
exit /b 0
:failed
echo Setup failed. Check Windows x64, Python 3.11-3.13, and pip access. See README.md.
pause
exit /b 1
