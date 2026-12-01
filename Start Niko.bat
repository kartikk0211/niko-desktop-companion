@echo off
setlocal
cd /d "%~dp0"
.venv\Scripts\python.exe main.py --text --web-chat
echo.
pause
