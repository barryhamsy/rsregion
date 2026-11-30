@echo off
setlocal enabledelayedexpansion
title RS REGION Payroll
cd /d "%~dp0"

echo ============================================================
echo   RS REGION Payroll - launcher
echo ============================================================
echo.

REM ---------------------------------------------------------------
REM 1) Locate Python (prefer the 'py' launcher, fall back to python)
REM ---------------------------------------------------------------
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [X] Python was not found on this PC.
    echo     Install Python 3.9 or newer from https://www.python.org/downloads/
    echo     and tick "Add python.exe to PATH" during setup.
    echo.
    pause
    exit /b 1
)

for /f "tokens=*" %%v in ('%PY% --version 2^>^&1') do set "PYVER=%%v"
echo [OK] Found %PYVER%   ^(using: %PY%^)
echo.

REM ---------------------------------------------------------------
REM 2) Check pip is available
REM ---------------------------------------------------------------
%PY% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo [X] pip is not available for this Python.
    echo     Run:  %PY% -m ensurepip --upgrade
    echo.
    pause
    exit /b 1
)

REM ---------------------------------------------------------------
REM 3) Check required dependencies
REM ---------------------------------------------------------------
echo Checking dependencies...
set "MISSING="
call :check flask   Flask
call :check reportlab reportlab
echo.

REM Optional (nicer desktop window) - reported but never blocks
%PY% -c "import webview" >nul 2>&1
if errorlevel 1 (
    echo   [optional]  pywebview  not installed - app will open in your browser
) else (
    echo   [optional]  pywebview  installed - app will open in its own window
)
echo.

REM ---------------------------------------------------------------
REM 4) Offer to install anything missing
REM ---------------------------------------------------------------
if defined MISSING (
    echo Missing required packages:!MISSING!
    echo Installing automatically from requirements.txt ...
    echo.
    %PY% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [X] pip install failed. Check your internet connection and try again.
        echo.
        pause
        exit /b 1
    )
    REM re-verify after install
    set "MISSING="
    echo.
    echo Re-checking...
    call :check flask   Flask
    call :check reportlab reportlab
    echo.
    if defined MISSING (
        echo [X] Still missing:!MISSING!
        echo.
        pause
        exit /b 1
    )
)

echo All required dependencies present.
echo.

REM ---------------------------------------------------------------
REM 5) First-run hint + launch
REM ---------------------------------------------------------------
if not exist "payroll.db" (
    echo No payroll.db found - starting empty.
    echo   Tip: run  run.bat --seed  to load the October 2026 sample data.
    echo.
)

echo Starting the app... ^(close this window to stop it^)
echo ------------------------------------------------------------
%PY% run.py %*

echo.
echo ------------------------------------------------------------
echo App stopped.
pause
exit /b 0

REM ===============================================================
REM :check  <import_name>  <display/pip_name>
REM ===============================================================
:check
%PY% -c "import %~1" >nul 2>&1
if errorlevel 1 (
    echo   [ MISSING ]  %~2
    set "MISSING=!MISSING! %~2"
) else (
    echo   [   OK    ]  %~2
)
exit /b 0
