@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_EXE="
if exist "D:\Users\Lenovo\AppData\Local\Programs\Python\Python312\python.exe" set "PYTHON_EXE=D:\Users\Lenovo\AppData\Local\Programs\Python\Python312\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined PYTHON_EXE if exist "%LocalAppData%\Programs\Python\Python311\python.exe" set "PYTHON_EXE=%LocalAppData%\Programs\Python\Python311\python.exe"
if not defined PYTHON_EXE (
    for /f "delims=" %%P in ('where python 2^>nul') do if not defined PYTHON_EXE set "PYTHON_EXE=%%P"
)

if not defined PYTHON_EXE (
    echo Python was not found. Install Python 3.12 or add it to PATH.
    pause
    exit /b 9009
)

echo Starting Tank War...
"%PYTHON_EXE%" "%~dp0main.py"
set "GAME_EXIT=%errorlevel%"
echo.
if not "%GAME_EXIT%"=="0" (
    echo Game exited with error code %GAME_EXIT%.
    echo Keep this window and send the error message to the developer.
) else (
    echo Game closed normally.
)
pause
