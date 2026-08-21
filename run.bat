@echo off
title GeoTrace — AI Road Network ^& Temporal Change Platform
cd /d "%~dp0"

echo ======================================================================
echo             Starting GeoTrace Platform Server...
echo ======================================================================
echo.

:: Check if Python is installed
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python is not found in your system PATH!
    echo Please install Python 3.9+ and add it to PATH.
    echo.
    pause
    exit /b 1
)

:: Launch browser in background after 2 seconds
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://localhost:8080"

:: Start the Flask server
echo [INFO] GeoTrace backend starting on http://localhost:8080 ...
echo [INFO] Press Ctrl+C in this window to stop the server at any time.
echo.
python server.py

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Server terminated with an error.
    pause
)
