@echo off
setlocal
cd /d "%~dp0"
set "BIRD_PYTHON=python"
if exist ".venv\Scripts\python.exe" set "BIRD_PYTHON=%~dp0.venv\Scripts\python.exe"
"%BIRD_PYTHON%" -B "%~dp02_app.py" --open-browser %*
if "%ERRORLEVEL%"=="3" goto setup
if errorlevel 1 pause
exit /b
:setup
echo Creating Python environment and installing requirements...
python -m venv "%~dp0.venv"
if errorlevel 1 goto failed
"%~dp0.venv\Scripts\python.exe" -m pip install -r "%~dp0requirements.txt"
if errorlevel 1 goto failed
"%~dp0.venv\Scripts\python.exe" -B "%~dp02_app.py" --open-browser %*
if errorlevel 1 pause
exit /b
:failed
echo Please install Python 3.12 and check the Internet connection.
pause
