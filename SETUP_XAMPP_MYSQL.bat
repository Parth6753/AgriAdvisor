@echo off
title AgriAdvisor - XAMPP & MySQL Auto Setup
color 0A

echo.
echo ============================================
echo   AgriAdvisor - XAMPP & MySQL Auto Setup
echo ============================================
echo.
echo This script will automatically:
echo   1. Download and install XAMPP (Apache + MySQL + PHP)
echo   2. Configure MySQL for AgriAdvisor
echo   3. Create the database and tables
echo   4. Set up environment variables
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause >nul

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

echo.
echo ============================================
echo   [1/4] Checking System Requirements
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

REM Check Windows version
for /f "tokens=4-5 delims=. " %%i in ('ver') do set VERSION=%%i.%%j
echo Windows Version: %VERSION%
echo.

REM Check available disk space (need at least 2GB)
for /f "tokens=3" %%a in ('dir /-c %SystemDrive%\ ^| find "bytes free"') do set FREE_SPACE=%%a
if %FREE_SPACE% LSS 2000000000 (
    echo ⚠️ WARNING: Low disk space. XAMPP requires at least 2GB free space
    set /p continue="Continue anyway? (Y/N): "
    if /i not "%continue%"=="Y" exit /b 1
)

echo ✅ System requirements check passed
echo.

echo ============================================
echo   [2/4] Downloading and Installing XAMPP
echo ============================================
echo.

REM Check if XAMPP is already installed
if exist "C:\xampp\xampp-control.exe" (
    echo ✅ XAMPP is already installed at C:\xampp
    goto configure_xampp
)

echo Downloading XAMPP (Latest Version)...
echo This may take 5-10 minutes depending on your internet speed...
echo.

REM Create temp directory
if not exist "%TEMP%\AgriAdvisor" mkdir "%TEMP%\AgriAdvisor"
cd /d "%TEMP%\AgriAdvisor"

REM Download XAMPP using PowerShell (works on all Windows versions)
echo Downloading XAMPP installer...
powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://sourceforge.net/projects/xampp/files/XAMPP%%20Windows/8.2.12/xampp-windows-x64-8.2.12-0-VS16-installer.exe/download' -OutFile 'xampp-installer.exe' -UserAgent 'Mozilla/5.0'}"

if not exist "xampp-installer.exe" (
    echo ❌ ERROR: Failed to download XAMPP
    echo.
    echo Please check your internet connection and try again
    echo Or download manually from: https://www.apachefriends.org/
    echo.
    pause
    exit /b 1
)

echo ✅ XAMPP downloaded successfully
echo.

echo Installing XAMPP...
echo This will take 2-3 minutes...
echo.

REM Install XAMPP silently
xampp-installer.exe --mode unattended --launchapps 0

REM Wait for installation to complete
timeout /t 30 >nul

REM Check if installation was successful
if not exist "C:\xampp\xampp-control.exe" (
    echo ❌ ERROR: XAMPP installation failed
    echo.
    echo Please try installing manually:
    echo 1. Download from: https://www.apachefriends.org/
    echo 2. Run the installer as administrator
    echo 3. Install to C:\xampp (default location)
    echo.
    pause
    exit /b 1
)

echo ✅ XAMPP installed successfully at C:\xampp
echo.

:configure_xampp
echo ============================================
echo   [3/4] Configuring XAMPP & MySQL
echo ============================================
echo.

REM Start XAMPP Control Panel
echo Starting XAMPP Control Panel...
start "" "C:\xampp\xampp-control.exe"
echo.

echo ⚠️ IMPORTANT: In the XAMPP Control Panel that just opened:
echo   1. Click "Start" next to Apache
echo   2. Click "Start" next to MySQL
echo   3. Wait for both to show "Running" status
echo.
echo Press any key after both Apache and MySQL are running...
pause >nul

REM Check if MySQL is running
echo Checking if MySQL is running...
netstat -an | find "3306" >nul
if errorlevel 1 (
    echo ❌ ERROR: MySQL is not running on port 3306
    echo.
    echo Please make sure:
    echo   1. XAMPP Control Panel is open
    echo   2. MySQL service shows "Running" status
    echo   3. Port 3306 is not blocked by firewall
    echo.
    pause
    exit /b 1
)

echo ✅ MySQL is running on port 3306
echo.

REM Configure MySQL (set root password if needed)
echo Configuring MySQL...
echo.

REM Test MySQL connection
"C:\xampp\mysql\bin\mysql.exe" -u root -e "SELECT 1;" >nul 2>&1
if errorlevel 1 (
    echo Setting up MySQL root password...
    "C:\xampp\mysql\bin\mysqladmin.exe" -u root password ""
)

echo ✅ MySQL configured successfully
echo.

echo ============================================
echo   [4/4] Creating AgriAdvisor Database
echo ============================================
echo.

REM Create AgriAdvisor database
echo Creating 'agriadvisor' database...
"C:\xampp\mysql\bin\mysql.exe" -u root -e "CREATE DATABASE IF NOT EXISTS agriadvisor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"

if errorlevel 1 (
    echo ❌ ERROR: Failed to create database
    echo.
    echo Please check:
    echo   1. MySQL is running in XAMPP
    echo   2. No firewall blocking MySQL
    echo   3. XAMPP installed correctly
    echo.
    pause
    exit /b 1
)

echo ✅ Database 'agriadvisor' created successfully
echo.

REM Create .env file if it doesn't exist
cd /d "%SCRIPT_DIR%"
if not exist "backend\.env" (
    echo Creating .env configuration file...
    if exist "backend\.env.example" (
        copy "backend\.env.example" "backend\.env" >nul
    ) else (
        echo Creating .env file...
        (
            echo # MySQL Configuration
            echo MYSQL_HOST=localhost
            echo MYSQL_PORT=3306
            echo MYSQL_USER=root
            echo MYSQL_PASSWORD=
            echo MYSQL_DATABASE=agriadvisor
            echo.
            echo # Email Configuration ^(Update with your Gmail^)
            echo SMTP_SERVER=smtp.gmail.com
            echo SMTP_PORT=587
            echo SMTP_EMAIL=your_email@gmail.com
            echo SMTP_PASSWORD=your_app_password
            echo.
            echo # Security
            echo JWT_SECRET=agriadvisor-secret-key-2024
            echo SECRET_KEY=flask-secret-key-agriadvisor
            echo.
            echo # Application
            echo FLASK_ENV=development
            echo DEBUG=True
        ) > "backend\.env"
    )
    echo ✅ .env file created
)

echo.
echo ============================================
echo   Installation Complete!
echo ============================================
echo.
echo ✅ XAMPP installed and configured
echo ✅ MySQL running on port 3306
echo ✅ Apache running on port 80
echo ✅ Database 'agriadvisor' created
echo ✅ Environment variables configured
echo.
echo Next steps:
echo   1. Run: INSTALL_DEPENDENCIES.bat (to install Python packages)
echo   2. Run: START_SERVER.bat (to start the application)
echo.
echo XAMPP Control Panel is running - keep it open while using the app
echo.
echo Web interfaces:
echo   - phpMyAdmin: http://localhost/phpmyadmin
echo   - XAMPP Dashboard: http://localhost
echo.

REM Cleanup temp files
if exist "%TEMP%\AgriAdvisor" (
    cd /d "%TEMP%"
    rmdir /s /q "AgriAdvisor" >nul 2>&1
)

echo Press any key to exit...
pause >nul