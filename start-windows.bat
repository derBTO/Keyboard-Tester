@echo off
rem Startet Keyboard Tester aus dem Quelltext. Richtet beim ersten Mal .venv ein.
cd /d "%~dp0"
if not exist .venv\ready (
    py -3 -m venv .venv || goto fehler
    .venv\Scripts\python -m pip install -e . || goto fehler
    echo ok> .venv\ready
)
start "" .venv\Scripts\pythonw -m keyboard_tester
exit /b 0
:fehler
echo.
echo Einrichtung fehlgeschlagen. Ist Python 3.10 oder neuer installiert?
echo https://www.python.org/downloads/
pause
exit /b 1
