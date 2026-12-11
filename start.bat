@echo off
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"

if not exist "app.py" (
    echo [ERROR] app.py not found. Please keep all files in the same folder.
    pause
    exit /b 1
)
if not exist "data\cet6_words.json" (
    echo [ERROR] data\cet6_words.json not found.
    pause
    exit /b 1
)

rem Use the same interpreter that "python" resolves to, then launch its
rem sibling pythonw.exe so no console window stays open.
set "PYEXE="
for /f "usebackq delims=" %%P in (`python -c "import sys;print(sys.executable)" 2^>nul`) do set "PYEXE=%%P"
if not defined PYEXE goto :no_python

set "PYW=%PYEXE:python.exe=pythonw.exe%"
if exist "%PYW%" goto :launch_gui

echo [INFO] pythonw.exe not found, starting with a console window...
python "%~dp0app.py"
if errorlevel 1 pause
exit /b 0

:launch_gui
start "" "%PYW%" "%~dp0app.py"
exit /b 0

:no_python
echo [ERROR] Python 3 not found.
echo Install Python from https://www.python.org/downloads/
echo Remember to check "Add python.exe to PATH" during installation.
pause
exit /b 1
