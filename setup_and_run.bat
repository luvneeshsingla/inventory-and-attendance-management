@echo off

REM Setup and Run Server - Automatically installs Python and dependencies
REM Created for Windows 10/11

echo ========================================
echo  Server Setup and Launch Script
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] Python is already installed
    python --version
    goto :check_pip
)

echo [INFO] Python not found. Downloading Python installer...
echo.

REM Download Python 3.11 installer (adjust version as needed)
set PYTHON_INSTALLER=python-3.11.7-amd64.exe
set PYTHON_URL=https://www.python.org/ftp/python/3.11.7/%PYTHON_INSTALLER%

REM Use PowerShell to download Python installer
echo Downloading Python from: %PYTHON_URL%
powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%PYTHON_URL%' -OutFile '%PYTHON_INSTALLER%'}"

if not exist %PYTHON_INSTALLER% (
    echo [ERROR] Failed to download Python installer
    echo Please download Python manually from: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo.
echo [INFO] Installing Python (this may take a few minutes)...
echo Please wait and follow any prompts...
echo.

REM Install Python silently with pip and add to PATH
start /wait %PYTHON_INSTALLER% /quiet InstallAllUsers=1 PrependPath=1 Include_pip=1 Include_test=0

REM Delete installer after installation
del %PYTHON_INSTALLER%

echo.
echo [OK] Python installation complete
echo.

REM Refresh environment variables
echo Refreshing environment...
call refreshenv >nul 2>&1

REM Verify Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Python command not found. Trying 'py' command...
    py --version >nul 2>&1
    if %errorlevel% neq 0 (
        echo [ERROR] Python installation failed or not in PATH
        echo Please restart your command prompt and try again
        pause
        exit /b 1
    )
    REM Use py launcher instead
    set PYTHON_CMD=py
    goto :check_pip
)

set PYTHON_CMD=python

:check_pip
echo.
echo [INFO] Checking pip...
%PYTHON_CMD% -m pip --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] pip not found. Installing pip...
    curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py
    %PYTHON_CMD% get-pip.py
    del get-pip.py
)

echo [OK] pip is available
echo.

REM Upgrade pip to latest version
echo [INFO] Upgrading pip...
%PYTHON_CMD% -m pip install --upgrade pip --quiet

echo.
echo ========================================
echo  Installing Required Packages
echo ========================================
echo.

REM Install required Python packages
echo [INFO] Installing Flask...
%PYTHON_CMD% -m pip install flask --quiet

echo [INFO] Installing Google API Client...
%PYTHON_CMD% -m pip install google-auth google-auth-oauthlib google-auth-httplib2 --quiet

echo [INFO] Installing Google Sheets API...
%PYTHON_CMD% -m pip install google-api-python-client --quiet

echo.
echo [OK] All packages installed successfully!
echo.

REM Check if credentials.json exists
if not exist credentials.json (
    echo ========================================
    echo  WARNING: credentials.json not found!
    echo ========================================
    echo.
    echo You need to download credentials.json from Google Cloud Console:
    echo 1. Go to: https://console.cloud.google.com/
    echo 2. Enable Google Sheets API
    echo 3. Create OAuth 2.0 credentials
    echo 4. Download and save as credentials.json in this folder
    echo.
    echo Press any key to open Google Cloud Console...
    pause >nul
    start https://console.cloud.google.com/apis/credentials
    echo.
    echo After downloading credentials.json, run this script again.
    pause
    exit /b 1
)

echo [OK] credentials.json found
echo.

REM Check if server.py exists
if not exist server.py (
    echo [ERROR] server.py not found in current directory!
    echo Please make sure server.py is in the same folder as this batch file.
    pause
    exit /b 1
)

echo ========================================
echo  Starting Server
echo ========================================
echo.
echo [INFO] Launching server.py...
echo.
echo The server will open automatically in your browser.
echo Press Ctrl+C to stop the server when done.
echo.

REM Run the server
%PYTHON_CMD% server.py

REM If server exits
echo.
echo ========================================
echo Server stopped
echo ========================================
pause
