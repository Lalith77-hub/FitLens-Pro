@echo off
cd /d "%~dp0"
py -3.13 -c "import sys" >nul 2>nul
if errorlevel 1 (
  python run.py
) else (
  py -3.13 run.py
)
if errorlevel 1 pause
