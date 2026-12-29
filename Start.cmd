@echo off
setlocal
cd /d "%~dp0"
if exist "BurmaldaMic.exe" if exist "app\BurmaldaMic.py" (
  start "" "BurmaldaMic.exe" %*
  exit /b 0
)
set "PYTHONUTF8=1"
set "P=%~dp0.venv\Scripts\python.exe"
set "VER="
if not exist "%P%" if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\selected-framework" set /p "BASE="<"%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\selected-framework"
if not exist "%P%" set "P=%BASE%\dependencies\python\python.exe"
if not exist "%P%" set "P=py"
if "%P%"=="py" (
  py -3.12 -c "import tkinter" || goto missing
  set "P=py"
  set "VER=-3.12"
)
if /I "%~1"=="setup" goto setup
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import tkinter" >nul 2>&1 && goto installed
)
"%P%" %VER% BurmaldaMic.py %*
goto end
:installed
if "%~1"=="" if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" "BurmaldaMic.py"
  exit /b 0
)
".venv\Scripts\python.exe" BurmaldaMic.py %*
goto end
:setup
"%P%" %VER% setup_ai.py
if errorlevel 1 goto failed
pause
exit /b 0
:missing
echo Install Python 3.12 x64 with Tk and py launcher from python.org.
:failed
echo Setup did not complete.
pause
exit /b 1
:end
if errorlevel 1 (
  echo BurmaldaMic could not start. See the error above.
  pause
  exit /b 1
)
exit /b 0

