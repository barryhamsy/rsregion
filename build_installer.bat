@echo off
setlocal
title Build RS REGION Payroll (.exe + Installer)
cd /d "%~dp0"

echo ============================================================
echo   Building RS REGION Payroll Desktop Executable ^& Installer
echo ============================================================
echo.

set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
    where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
    echo [X] Python not found.
    pause
    exit /b 1
)

echo [1/3] Compiling standalone application with PyInstaller...
%PY% -m PyInstaller --noconfirm --clean RS_REGION_Payroll.spec
if errorlevel 1 (
    echo [X] PyInstaller build failed.
    pause
    exit /b 1
)

echo.
echo [2/3] Copying starter database into dist\RS_REGION_Payroll...
if exist "payroll.db" (
    copy /Y "payroll.db" "dist\RS_REGION_Payroll\payroll.db" >nul
)

echo.
echo [3/3] Compiling Windows Installer with Inno Setup...
set "ISCC="
if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if defined ISCC (
    "%ISCC%" installer.iss
    if errorlevel 1 (
        echo [X] Inno Setup build failed.
        pause
        exit /b 1
    )
    echo.
    echo ============================================================
    echo   SUCCESS!
    echo   - Installer:  RS_REGION_Payroll_Setup.exe
    echo   - App Folder: dist\RS_REGION_Payroll\RS_REGION_Payroll.exe
    echo ============================================================
) else (
    echo [!] Inno Setup 6 not found. Standalone app is ready at:
    echo     dist\RS_REGION_Payroll\RS_REGION_Payroll.exe
)

pause
