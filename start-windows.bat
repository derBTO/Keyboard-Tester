@echo off
rem Starts Keyboard Tester from source. Sets up .venv on the first run.
cd /d "%~dp0"
if not exist .venv\ready (
    py -3 -m venv .venv || goto failed
    .venv\Scripts\python -m pip install -e . || goto failed
    echo ok> .venv\ready
)
start "" .venv\Scripts\pythonw -m keyboard_tester
exit /b 0
:failed
echo.
echo Setup failed. Is Python 3.10 or newer installed?
echo https://www.python.org/downloads/
pause
exit /b 1
