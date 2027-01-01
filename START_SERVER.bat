@echo off
chcp 65001 >nul
title AgriAdvisor - Backend Server
color 0A

echo.
echo ============================================
echo   AgriAdvisor - Backend Server
echo ============================================
echo.

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

echo ============================================
echo   [1/4] Checking Prerequisites
echo ============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: Python is not installed or not in PATH
    echo.
    echo Please install Python 3.11+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH", then run:
    echo   pip install -r requirements.txt
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✅ Python %PYTHON_VERSION% found

REM Check if backend directory exists
if not exist "backend" (
    echo ❌ ERROR: backend directory not found
    echo.
    echo Please run this script from the project root directory
    echo Current directory: %CD%
    echo.
    pause
    exit /b 1
)

echo ✅ Backend directory found

REM Check if .env file exists in project root folder
if not exist ".env" (
    echo ❌ ERROR: .env file not found
    echo.
    echo Please create .env from .env.example in the project root folder
    echo.
    pause
    exit /b 1
)

echo ✅ Configuration file found
echo.

echo ============================================
echo   [2/4] Checking MySQL Service
echo ============================================
echo.

findstr /R /B "DATABASE_URL=." ".env" >nul 2>&1
if not errorlevel 1 (
    echo ✅ Remote DATABASE_URL configured in .env ^(skipping local port 3306 check^)
) else (
    netstat -an | find "3306" >nul
    if errorlevel 1 (
        echo ❌ ERROR: MySQL is not running on port 3306
        echo.
        echo Please start XAMPP / MySQL services, or set DATABASE_URL in .env:
        echo   1. Open XAMPP Control Panel
        echo   2. Start Apache ^(optional, for phpMyAdmin^)
        echo   3. Start MySQL
        echo.
        pause
        exit /b 1
    )
    echo ✅ MySQL is running on port 3306
)

echo.

echo ============================================
echo   [3/4] Testing Database Connection
echo ============================================
echo.

REM Test database connection using root .env configuration (supports DATABASE_URL + SSL or local MySQL)
cd backend
python -c "import os; from config import Config; from database import create_database_if_not_exists; from sqlalchemy import create_engine, text; (not os.getenv('DATABASE_URL')) and create_database_if_not_exists({'MYSQL_HOST': Config.MYSQL_HOST, 'MYSQL_PORT': Config.MYSQL_PORT, 'MYSQL_USER': Config.MYSQL_USER, 'MYSQL_PASSWORD': Config.MYSQL_PASSWORD, 'MYSQL_DATABASE': Config.MYSQL_DATABASE}); eng = create_engine(Config.SQLALCHEMY_DATABASE_URI, **Config.SQLALCHEMY_ENGINE_OPTIONS); c = eng.connect(); c.execute(text('SELECT 1')); c.close(); print('Database connection successful')"
if errorlevel 1 (
    echo ❌ ERROR: Cannot connect to MySQL
    echo.
    echo Please check:
    echo   1. MySQL is running ^(or DATABASE_URL is reachable^)
    echo   2. Required packages are installed ^(pip install -r requirements.txt^)
    echo   3. .env has correct DATABASE_URL or MYSQL_* settings
    echo.
    pause
    exit /b 1
)

echo.

echo ============================================
echo   [4/4] Starting Application Server
echo ============================================
echo.

echo Starting AgriAdvisor Backend Server...
echo.
echo Server will be available at:
echo   - Frontend: http://localhost:5000
echo   - API: http://localhost:5000/api/*
echo.
echo Database: MySQL (configured via .env)
echo.
echo Opening website in 5 seconds...
echo Press Ctrl+C to stop the server
echo.

REM Start backend server and capture output
echo Starting Flask server...
start /B python app_mysql.py

REM Wait for server to start
echo Waiting for server to initialize...
timeout /t 5 /nobreak >nul

REM Test if server is responding
echo Testing server response...
curl -s http://localhost:5000/api/health >nul 2>&1
if errorlevel 1 (
    echo ⚠️ WARNING: Server may not have started properly
    echo Check for error messages above
    echo.
) else (
    echo ✅ Server is responding
)

REM Open splash screen in default browser
echo Opening website in browser...
start http://localhost:5000

REM Keep window open to show server logs
echo.
echo ============================================
echo   Website opened in browser! 🎉
echo ============================================
echo.
echo ✅ Backend server is running
echo ✅ Database connected
echo ✅ Website available at: http://localhost:5000
echo.
echo Useful links:
echo   - Application: http://localhost:5000
echo   - phpMyAdmin: http://localhost/phpmyadmin
echo   - XAMPP Control: C:\xampp\xampp-control.exe
echo.
echo Press Ctrl+C to stop the server
echo.

REM Wait indefinitely to keep server running
pause
