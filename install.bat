@echo off
setlocal
cd /d "%~dp0"

set "VERCHECK=import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 13))"
set "PY="
if defined PYTHON set "PY="%PYTHON%""
if not defined PYTHON for %%V in (3.13 3.12 3.11 3.10) do if not defined PY py -%%V -c "" >nul 2>nul && set "PY=py -%%V"
if not defined PY set "PY=python"

%PY% -c "%VERCHECK%" >nul 2>nul
if errorlevel 1 (
    echo Python 3.10-3.13 is required. Pygame has no build for Python 3.14+ yet.
    echo Install Python 3.12 from https://www.python.org/downloads/
    echo Or run: set PYTHON=C:\path\to\python.exe and then install.bat
    pause
    exit /b 1
)
echo Using Python: %PY%

if exist ".venv\Scripts\python.exe" .venv\Scripts\python.exe -c "%VERCHECK%" >nul 2>nul || (
    echo .venv uses a Python version outside 3.10-3.13. Recreating it ...
    rmdir /s /q .venv
)
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment in .venv ...
    %PY% -m venv .venv
    if errorlevel 1 goto fail
)

set "TARGET=."
if /i "%~1"=="dev" set "TARGET=.[test]"

.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto fail
rem FingerReader (finger-reader-lib) is installed from PyPI at version 0.2.0, pinned in pyproject.toml
.venv\Scripts\python.exe -m pip install -e "%TARGET%"
if errorlevel 1 goto fail

echo.
echo Done. Start the game with play.bat
pause
exit /b 0

:fail
echo.
echo Installation failed. Read the messages above.
pause
exit /b 1
