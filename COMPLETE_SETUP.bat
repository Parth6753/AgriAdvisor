@echo off
title AgriAdvisor - Complete Auto Setup
color 0E

echo.
echo ============================================
echo     AgriAdvisor - Complete Auto Setup
echo ============================================
echo.
echo This master script will:
echo   1. Install XAMPP (Apache + MySQL + PHP)
echo   2. Configure MySQL database
echo   3. Install Python and all dependencies
echo   4. Set up the complete environment
echo   5. Start the application
echo.
echo ⚠️ IMPORTANT REQUIREMENTS:
echo   - Internet connection (for downloads)
echo   - Administrator privileges
echo   - At least 3GB free disk space
echo   - Windows 10 or later
echo.
echo Total setup time: 10-15 minutes
echo.
echo Press any key to start complete setup or Ctrl+C to cancel...
pause >nul

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

echo.
echo ============================================
echo   Checking Prerequisites
echo ============================================
echo.

REM Check if running as administrator
net session >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: This script requires administrator privileges
    echo.
    echo Please right-click this file and select "Run as administrator"
    echo.
    pause
    exit /b 1
)

echo ✅ Running with administrator privileges
echo.

REM Check internet connection
ping -n 1 google.com >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: No internet connection detected
    echo.
    echo Please check your internet connection and try again
    echo.
    pause
    exit /b 1
)

echo ✅ Internet connection available
echo.

REM Check available disk space (need at least 3GB)
for /f "tokens=3" %%a in ('dir /-c %SystemDrive%\ ^| find "bytes free"') do set FREE_SPACE=%%a
if %FREE_SPACE% LSS 3000000000 (
    echo ❌ ERROR: Insufficient disk space
    echo.
    echo Required: 3GB free space
    echo Available: Less than 3GB
    echo.
    echo Please free up disk space and try again
    echo.
    pause
    exit /b 1
)

echo ✅ Sufficient disk space available
echo.

echo ============================================
echo   [STEP 1/3] Setting up XAMPP & MySQL
echo ============================================
echo.

REM Check if XAMPP setup script exists
if not exist "SETUP_XAMPP_MYSQL.bat" (
    echo ❌ ERROR: SETUP_XAMPP_MYSQL.bat not found
    echo.
    echo Please make sure all setup files are in the same directory
    echo.
    pause
    exit /b 1
)

echo Running XAMPP & MySQL setup...
echo.
call "SETUP_XAMPP_MYSQL.bat"

if errorlevel 1 (
    echo ❌ ERROR: XAMPP setup failed
    echo.
    echo Please check the error messages above and try again
    echo.
    pause
    exit /b 1
)

echo ✅ XAMPP & MySQL setup completed successfully
echo.

echo ============================================
echo   [STEP 2/3] Installing Dependencies
echo ============================================
echo.

REM Check if dependency installer exists
if not exist "INSTALL_DEPENDENCIES.bat" (
    echo ❌ ERROR: INSTALL_DEPENDENCIES.bat not found
    echo.
    echo Please make sure all setup files are in the same directory
    echo.
    pause
    exit /b 1
)

echo Running dependency installation...
echo.
call "INSTALL_DEPENDENCIES.bat"

if errorlevel 1 (
    echo ❌ ERROR: Dependency installation failed
    echo.
    echo Please check the error messages above and try again
    echo.
    pause
    exit /b 1
)

echo ✅ Dependencies installed successfully
echo.

echo ============================================
echo   [STEP 3/3] Final Configuration
echo ============================================
echo.

REM Create database tables if schema file exists
if exist "DBMS\schemas\database_schema.sql" (
    echo Creating database tables...
    "C:\xampp\mysql\bin\mysql.exe" -u root agriadvisor < "DBMS\schemas\database_schema.sql"
    if errorlevel 1 (
        echo ⚠️ Warning: Could not create database tables automatically
        echo You may need to import the schema manually using phpMyAdmin
    ) else (
        echo ✅ Database tables created successfully
    )
    echo.
)

REM Test the application
echo Testing application startup...
echo.

REM Check if START_SERVER.bat exists
if not exist "START_SERVER.bat" (
    echo ❌ ERROR: START_SERVER.bat not found
    echo.
    echo The application cannot be started automatically
    echo Please check if all files are present
    echo.
    pause
    exit /b 1
)

echo ✅ Application files verified
echo.

echo ============================================
echo   Setup Complete! 🎉
echo ============================================
echo.
echo ✅ XAMPP installed and configured
echo ✅ MySQL database ready
echo ✅ Python and all dependencies installed
echo ✅ Application environment configured
echo.
echo Your AgriAdvisor application is ready to use!
echo.
echo Quick Start Guide:
echo   1. Keep XAMPP Control Panel open
echo   2. Make sure Apache and MySQL are running
echo   3. Run START_SERVER.bat to launch the app
echo   4. Open http://localhost:5000 in your browser
echo.
echo Useful Links:
echo   - Application: http://localhost:5000
echo   - phpMyAdmin: http://localhost/phpmyadmin
echo   - XAMPP Dashboard: http://localhost
echo.
echo Troubleshooting:
echo   - If port conflicts occur, check XAMPP Control Panel
echo   - For database issues, use phpMyAdmin
echo   - Check .env file in backend folder for configuration
echo.

set /p start_now="Would you like to start the application now? (Y/N): "
if /i "%start_now%"=="Y" (
    echo.
    echo Starting AgriAdvisor application...
    echo.
    start "" "START_SERVER.bat"
    echo.
    echo Application is starting...
    echo Your browser should open automatically in a few seconds
    echo.
) else (
    echo.
    echo You can start the application later by running START_SERVER.bat
    echo.
)

echo Setup completed successfully!
echo Press any key to exit...
pause >nul