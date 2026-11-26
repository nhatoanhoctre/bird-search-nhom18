@echo off
call "%~dp0CHAY_DEMO.bat" --evaluate
set "BIRD_EVALUATION_EXIT=%ERRORLEVEL%"
pause
exit /b %BIRD_EVALUATION_EXIT%
