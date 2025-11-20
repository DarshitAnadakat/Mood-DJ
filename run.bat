@echo off
REM MOOD DJ - Automated Setup and Run Script for Windows
REM Created by: Avani Varma, Vedant Yadav, Sanika Patil

echo ========================================
echo    MOOD DJ - Facial Emotion Recognition
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

echo [INFO] Python found:
python --version
echo.

REM Check if virtual environment exists
if not exist ".venv" (
    echo [INFO] Creating virtual environment...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment
        pause
        exit /b 1
    )
    echo [SUCCESS] Virtual environment created
    echo.
) else (
    echo [INFO] Virtual environment already exists
    echo.
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call .venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo [ERROR] Failed to activate virtual environment
    pause
    exit /b 1
)
echo.

REM Upgrade pip
echo [INFO] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo.

REM Install dependencies
echo [INFO] Installing dependencies...
echo This may take a few minutes on first run...
echo.
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies
    pause
    exit /b 1
)
echo [SUCCESS] All dependencies installed
echo.

REM Check if songs folder exists
if not exist "songs" (
    echo [WARNING] Songs folder not found
    echo Creating songs folder structure...
    mkdir songs\happy songs\sad songs\angry songs\neutral songs\surprise songs\fear songs\disgust
    echo [INFO] Please add music files to the songs folders
    echo.
)

REM Run the Flask application
echo ========================================
echo    Starting MOOD DJ Application
echo ========================================
echo.
echo [INFO] Server will start on http://127.0.0.1:5001
echo [INFO] Press Ctrl+C to stop the server
echo.
echo Opening browser in 3 seconds...
timeout /t 3 /nobreak >nul
start http://127.0.0.1:5001
echo.

python app.py

REM Deactivate virtual environment on exit
deactivate
