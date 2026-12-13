@echo off
cd /d "%~dp0" || exit /b 1
python -B -X utf8 start.py
if errorlevel 1 pause
