@echo off
cd /d "%~dp0"
runtime\python.exe -B -X utf8 app\BurmaldaMic.py --test-ui
runtime\python.exe -B -X utf8 app\install48.py
runtime\python.exe -B -X utf8 app\prerequisites.py --check
pause
