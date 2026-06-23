@echo off
REM Run this project with the Python inside .venv313.
REM This works even when python is not configured in system PATH.

cd /d "%~dp0"
".venv313\Scripts\python.exe" parse_genbank.py

pause
