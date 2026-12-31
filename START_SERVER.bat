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
    echo Please install Python 3.10+ from https://www.python.org/
    echo Make sure to check "Add Python to PATH", then run:
    echo   pip install -r backend\requirements.txt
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

REM Check if .env file exists in parent root folder
if not exist "..\.env" (
    echo ❌ ERROR: ..\.env file not found
    echo.
    echo Please create .env from .env.example in the parent AgriAdvisor folder
    echo.
    pause
    exit /b 1
)

echo ✅ Configuration file found
echo.

echo ============================================
echo   [2/4] Checking XAMPP Services
echo ============================================
echo.

REM Check if MySQL is running
netstat -an | find "3306" >nul
if errorlevel 1 (
    echo ❌ ERROR: MySQL is not running on port 3306
    echo.
    echo Please start XAMPP / MySQL services:
    echo   1. Open XAMPP Control Panel
    echo   2. Start Apache
    echo   3. Start MySQL
    echo.
    pause
    exit /b 1
)

echo ✅ MySQL is running on port 3306

REM Check if Apache is running (optional check)
netstat -an | find "80 " >nul
if errorlevel 1 (
    echo ⚠️ WARNING: Apache may not be running on port 80
    echo This is optional but recommended for phpMyAdmin access
) else (
    echo ✅ Apache is running on port 80
)

echo.

echo ============================================
echo   [3/4] Testing Database Connection
echo ============================================
echo.

REM Test MySQL connection using parent .env configuration (creates DB if needed)
cd backend
python -c "from config import Config; import pymysql; conn = pymysql.connect(host=Config.MYSQL_HOST, port=Config.MYSQL_PORT, user=Config.MYSQL_USER, password=Config.MYSQL_PASSWORD); cur = conn.cursor(); cur.execute(f'CREATE DATABASE IF NOT EXISTS `{Config.MYSQL_DATABASE}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci'); conn.close(); print(f'✅ MySQL connected and database \"{Config.MYSQL_DATABASE}\" is ready')"
if errorlevel 1 (
    echo ❌ ERROR: Cannot connect to MySQL
    echo.
    echo Please check:
    echo   1. MySQL is running
    echo   2. Required packages are installed ^(pip install -r backend\requirements.txt^)
    echo   3. ..\.env has correct MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD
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
echo Database: MySQL (agriadvisor)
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
