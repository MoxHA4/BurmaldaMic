@echo off
cd /d "%~dp0"
if exist "runtime\python.exe" (
  runtime\python.exe -B -X utf8 app\prerequisites.py
) else (
  .venv\Scripts\python.exe prerequisites.py
)
pause
