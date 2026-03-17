@echo off

REM Quick Run Server - For systems with Python already installed

echo ========================================
echo  Quick Server Launch
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found!
    echo.
    echo Please run setup_and_run.bat instead to install Python automatically.
    echo Or download Python from: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [OK] Python found:
python --version
echo.

REM Install/upgrade required packages
echo [INFO] Installing required packages...
echo.

python -m pip install --upgrade flask google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client --quiet

if %errorlevel% neq 0 (
    echo [WARNING] Package installation had issues. Trying again...
    python -m pip install flask google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client
)

echo.
echo [OK] Packages ready!
echo.

REM Check for credentials
if not exist credentials.json (
    echo [WARNING] credentials.json not found!
    echo You need Google Cloud credentials to run this server.
    echo.
    pause
)

REM Check for server.py
if not exist server.py (
    echo [ERROR] server.py not found!
    pause
    exit /b 1
)

echo ========================================
echo  Starting Server...
echo ========================================
echo.
echo Server will open in your browser automatically.
echo Press Ctrl+C to stop the server.
echo.

REM Run server
python server.py

echo.
echo Server stopped.
pause
