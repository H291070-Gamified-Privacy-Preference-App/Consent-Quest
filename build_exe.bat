@echo off
rem Builds dist\ConsentQuest.exe. Double-click this file, or run it from a terminal.
cd /d "%~dp0"

if exist .venv\Scripts\python.exe (
    set PY=.venv\Scripts\python.exe
) else (
    set PY=python
)

echo Installing build tools...
%PY% -m pip install --quiet -r requirements.txt pyinstaller || goto :fail

echo Building ConsentQuest.exe (takes about a minute)...
%PY% -m PyInstaller --noconfirm --log-level WARN ConsentQuest.spec || goto :fail

echo Checking that it starts...
set SDL_VIDEODRIVER=dummy
set SDL_AUDIODRIVER=dummy
dist\ConsentQuest.exe --smoke-test
if not exist dist\output\smoke_test.txt goto :fail
set SDL_VIDEODRIVER=
set SDL_AUDIODRIVER=

echo.
echo Done: dist\ConsentQuest.exe
echo Copy it anywhere and double-click to play. It saves to an "output" folder next to itself.
pause
exit /b 0

:fail
echo.
echo Build failed. Scroll up for the error.
pause
exit /b 1
