@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto deps
py -3 -m venv .venv 2>nul
if errorlevel 1 python -m venv .venv
if not exist "%PY%" goto failed
:deps
"%PY%" -c "import sys; sys.exit(sys.version_info < (3,10))"
if errorlevel 1 goto failed
"%PY%" -c "import starter, uvicorn" 2>nul
if errorlevel 1 (
  "%PY%" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
echo Open http://127.0.0.1:8003/docs in your browser. Stop with Ctrl+C.
"%PY%" -m uvicorn starter:app --host 127.0.0.1 --port 8003
if not errorlevel 1 exit /b 0
:failed
echo Check Python 3.10+, internet access and port 8003. See README.md.
pause
exit /b 1
