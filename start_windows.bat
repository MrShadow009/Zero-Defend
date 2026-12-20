@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv || goto failed
)
if not exist ".venv\zd-installed" (
  .venv\Scripts\python.exe -m pip install -r requirements.txt || goto failed
  echo installed > .venv\zd-installed
)
.venv\Scripts\python.exe setup_live.py || goto failed
echo Open http://127.0.0.1:8000/ in your browser. Keep this window open.
.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --noreload
exit /b
:failed
echo Startup failed. See README.md for installation and troubleshooting.
pause
exit /b 1
