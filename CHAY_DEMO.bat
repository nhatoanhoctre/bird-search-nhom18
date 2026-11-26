@echo off
setlocal
cd /d "%~dp0"
set "BIRD_ENTRY=2_app.py"
set "BIRD_ARGS=--open-browser %*"
if /I "%~1"=="--evaluate" (
    set "BIRD_ENTRY=3_evaluate.py"
    set "BIRD_ARGS="
)
set "BIRD_PYTHON=python"
if exist ".venv\Scripts\python.exe" set "BIRD_PYTHON=%~dp0.venv\Scripts\python.exe"
"%BIRD_PYTHON%" -B "%~dp0%BIRD_ENTRY%" %BIRD_ARGS%
if "%ERRORLEVEL%"=="3" goto setup
set "BIRD_EXIT=%ERRORLEVEL%"
if errorlevel 1 pause
exit /b %BIRD_EXIT%
:setup
echo Creating Python environment and installing requirements...
python -m venv "%~dp0.venv"
if errorlevel 1 goto failed
"%~dp0.venv\Scripts\python.exe" -m pip install numpy==2.5.4 opencv-python-headless==5.0.0.93 scipy==1.18.1 scikit-image==0.26.0 Pillow==13.0.0 Flask==3.1.3
if errorlevel 1 goto failed
"%~dp0.venv\Scripts\python.exe" -B "%~dp0%BIRD_ENTRY%" %BIRD_ARGS%
set "BIRD_EXIT=%ERRORLEVEL%"
if errorlevel 1 pause
exit /b %BIRD_EXIT%
:failed
echo Please install Python 3.12 and check the Internet connection.
pause
exit /b 1
