@echo off
title Deployment Issue Tracker

where python >nul 2>nul
if %errorlevel%==0 (
    python "%~dp0tracker.py"
    exit /b
)

where python3 >nul 2>nul
if %errorlevel%==0 (
    python3 "%~dp0tracker.py"
    exit /b
)

echo.
echo  Python is not installed or not in your PATH.
echo.
echo  To install Python:
echo    1. Go to https://www.python.org/downloads/
echo    2. Download Python 3.9 or newer
echo    3. IMPORTANT: Check "Add Python to PATH" during install
echo    4. Run this file again
echo.
echo  Or install from the Microsoft Store:
echo    1. Open Microsoft Store
echo    2. Search for "Python"
echo    3. Install Python 3.12 or newer
echo    4. Run this file again
echo.
pause
