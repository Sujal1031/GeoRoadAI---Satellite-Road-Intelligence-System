@echo off
title GeoRoadAI — AI Road Network & Temporal Change Platform
cd /d "%~dp0"

echo ======================================================================
echo             Starting GeoRoadAI Unified Platform
echo ======================================================================
echo.

:: Detect Python executable
set "PY_CMD="
where python >nul 2>nul
if %errorlevel% equ 0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>nul
    if %errorlevel% equ 0 (
        set "PY_CMD=py"
    )
)

if "%PY_CMD%"=="" (
    echo [ERROR] Python is not found in your system PATH!
    echo Please install Python 3.9+ and add it to PATH.
    echo.
    pause
    exit /b 1
)

:: Pre-launch browser opener in background
start "" cmd /c "powershell -Command Start-Sleep -Milliseconds 1200; Start-Process 'http://localhost:8080'" 2>nul

:: Start the unified Flask backend & frontend server
echo [INFO] GeoRoadAI backend & frontend active at: http://localhost:8080
echo [INFO] Launching interactive interface in your default browser...
echo [INFO] Press Ctrl+C in this terminal window to stop the server.
echo.
%PY_CMD% server.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Server encountered an issue during execution.
    pause
)

