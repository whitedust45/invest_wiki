@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
python invest.py ledger --open --host 127.0.0.1
if errorlevel 1 pause
