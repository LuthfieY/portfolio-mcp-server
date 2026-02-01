@echo off
REM Setup script for Portfolio MCP Server (Windows)

echo ================================
echo Portfolio MCP Server - Setup
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.10 or higher
    pause
    exit /b 1
)

echo [1/5] Creating virtual environment...
python -m venv venv
if errorlevel 1 (
    echo ERROR: Failed to create virtual environment
    pause
    exit /b 1
)

echo [2/5] Activating virtual environment...
call venv\Scripts\activate.bat

echo [3/5] Upgrading pip...
python -m pip install --upgrade pip

echo [4/5] Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo [5/5] Setting up environment file...
if not exist .env (
    copy .env.example .env
    echo Created .env file from .env.example
    echo.
    echo IMPORTANT: Please edit .env and add your credentials:
    echo   - PORTFOLIO_API_USERNAME
    echo   - PORTFOLIO_API_PASSWORD
    echo   - JENKINS_USERNAME (if using Jenkins)
    echo   - JENKINS_API_TOKEN (if using Jenkins)
    echo.
) else (
    echo .env file already exists, skipping...
)

echo.
echo ================================
echo Setup Complete!
echo ================================
echo.
echo Next steps:
echo 1. Edit .env file with your credentials
echo 2. Run: .\venv\Scripts\activate
echo 3. Run: python src\main.py
echo.
echo To use with Claude Desktop, add this to claude_desktop_config.json:
echo {
echo   "mcpServers": {
echo     "portfolio": {
echo       "command": "%CD%\venv\Scripts\python.exe",
echo       "args": ["%CD%\src\main.py"]
echo     }
echo   }
echo }
echo.
pause
