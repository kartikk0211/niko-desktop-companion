@echo off
setlocal
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js is required for the desktop window. Install the free Node.js LTS release from https://nodejs.org, then run this setup again.
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo npm was not found. Reinstall Node.js LTS from https://nodejs.org and run this setup again.
  pause
  exit /b 1
)
echo Installing Niko's desktop window from the official npm registry. This is a one-time setup.
npm --prefix desktop install --no-audit --no-fund
if errorlevel 1 (
  echo Setup did not finish. Check your internet connection and run this file again.
  pause
  exit /b 1
)
node desktop\node_modules\electron\install.js
if errorlevel 1 (
  echo Electron's desktop files did not finish downloading. Check your internet connection and run this file again.
  pause
  exit /b 1
)
echo.
echo Desktop setup is complete. Double-click Start Niko Desktop.bat to launch her.
pause
