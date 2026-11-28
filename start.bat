@echo off
rem Double-click to open NightShift. Keep this window open while you use it.
cd /d "%~dp0"
start "" /min cmd /c "ping -n 3 127.0.0.1 >nul & start http://127.0.0.1:8765/"
python nightshift.py dashboard
pause
