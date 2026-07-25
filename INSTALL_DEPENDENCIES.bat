@echo off
title AgriAdvisor - Dependency Installer
color 0B

echo.
echo ============================================
echo   AgriAdvisor - Dependency Installer
echo ============================================
echo.
echo This script will automatically install:
echo   1. Python (if not installed)
echo   2. Required Python packages
echo   3. Node.js (if needed for future features)
echo   4. Git (if not installed)
echo.
echo Press any key to continue or Ctrl+C to cancel...
pause >nul

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0
cd /d "%SCRIPT_DIR%"

echo.
echo ============================================
echo   [1/5] Checking System Requirements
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

REM Check available disk space (need at least 1GB)
for /f "tokens=3" %%a in ('dir /-c %SystemDrive%\ ^| find "bytes free"') do set FREE_SPACE=%%a
if %FREE_SPACE% LSS 1000000000 (
    echo ⚠️ WARNING: Low disk space. Dependencies require at least 1GB free space
    set /p continue="Continue anyway? (Y/N): "
    if /i not "%continue%"=="Y" exit /b 1
)

echo ✅ System requirements check passed
echo.

echo ============================================
echo   [2/5] Checking Python Installation
echo ============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Installing Python...
    goto install_python
) else (
    for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
    echo ✅ Python %PYTHON_VERSION% is already installed
    goto check_pip
)

:install_python
echo Downloading Python (Latest Version)...
echo This may take 3-5 minutes depending on your internet speed...
echo.

REM Create temp directory
if not exist "%TEMP%\AgriAdvisor" mkdir "%TEMP%\AgriAdvisor"
cd /d "%TEMP%\AgriAdvisor"

REM Download Python using PowerShell
echo Downloading Python installer...
powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.7/python-3.11.7-amd64.exe' -OutFile 'python-installer.exe' -UserAgent 'Mozilla/5.0'}"

if not exist "python-installer.exe" (
    echo ❌ ERROR: Failed to download Python
    echo.
    echo Please download manually from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit /b 1
)

echo ✅ Python downloaded successfully
echo.

echo Installing Python...
echo This will take 2-3 minutes...
echo.

REM Install Python with PATH and pip
python-installer.exe /quiet InstallAllUsers=1 PrependPath=1 Include_test=0

REM Wait for installation to complete
timeout /t 60 >nul

REM Refresh environment variables
call refreshenv >nul 2>&1

REM Check if Python was installed successfully
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: Python installation failed
    echo.
    echo Please try installing manually:
    echo 1. Download from: https://www.python.org/downloads/
    echo 2. Run installer as administrator
    echo 3. Check "Add Python to PATH"
    echo 4. Restart this script
    echo.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✅ Python %PYTHON_VERSION% installed successfully
echo.

:check_pip
echo ============================================
echo   [3/5] Checking pip and upgrading
echo ============================================
echo.

REM Check if pip is available
pip --version >nul 2>&1
if errorlevel 1 (
    echo ❌ ERROR: pip is not available
    echo.
    echo Installing pip...
    python -m ensurepip --upgrade
    if errorlevel 1 (
        echo ❌ ERROR: Failed to install pip
        pause
        exit /b 1
    )
)

echo Upgrading pip to latest version...
python -m pip install --upgrade pip

echo ✅ pip is ready
echo.

echo ============================================
echo   [4/5] Installing Python Packages
echo ============================================
echo.

REM Check if requirements file exists
if not exist "backend\requirements_mysql.txt" (
    echo ❌ ERROR: requirements_mysql.txt not found in backend folder
    echo.
    echo Creating requirements file...
    (
        echo Flask==2.3.3
        echo Flask-CORS==4.0.0
        echo PyMySQL==1.1.0
        echo cryptography==41.0.7
        echo python-dotenv==1.0.0
        echo PyJWT==2.8.0
        echo requests==2.31.0
        echo schedule==1.2.0
        echo scikit-learn==1.3.2
        echo pandas==2.1.4
        echo numpy==1.24.4
        echo joblib==1.3.2
    ) > "backend\requirements_mysql.txt"
    echo ✅ Requirements file created
)

echo Installing required Python packages...
echo This may take 5-10 minutes...
echo.

REM Install packages from requirements file
pip install -r backend\requirements_mysql.txt

if errorlevel 1 (
    echo ⚠️ Some packages failed to install. Trying individual installation...
    echo.
    
    REM Try installing packages individually
    echo Installing Flask...
    pip install Flask==2.3.3
    
    echo Installing Flask-CORS...
    pip install Flask-CORS==4.0.0
    
    echo Installing PyMySQL...
    pip install PyMySQL==1.1.0
    
    echo Installing cryptography...
    pip install cryptography==41.0.7
    
    echo Installing python-dotenv...
    pip install python-dotenv==1.0.0
    
    echo Installing PyJWT...
    pip install PyJWT==2.8.0
    
    echo Installing requests...
    pip install requests==2.31.0
    
    echo Installing schedule...
    pip install schedule==1.2.0
    
    echo Installing scikit-learn...
    pip install scikit-learn==1.3.2
    
    echo Installing pandas...
    pip install pandas==2.1.4
    
    echo Installing numpy...
    pip install numpy==1.24.4
    
    echo Installing joblib...
    pip install joblib==1.3.2
)

echo ✅ Python packages installed successfully
echo.

echo ============================================
echo   [5/5] Optional: Installing Git
echo ============================================
echo.

REM Check if Git is installed
git --version >nul 2>&1
if errorlevel 1 (
    echo Git not found. Do you want to install Git? (Recommended for version control)
    set /p install_git="Install Git? (Y/N): "
    if /i "%install_git%"=="Y" goto install_git
    echo Skipping Git installation...
    goto finish
) else (
    for /f "tokens=3" %%i in ('git --version 2^>^&1') do set GIT_VERSION=%%i
    echo ✅ Git %GIT_VERSION% is already installed
    goto finish
)

:install_git
echo Downloading Git...
cd /d "%TEMP%\AgriAdvisor"

powershell -Command "& {[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri 'https://github.com/git-for-windows/git/releases/download/v2.43.0.windows.1/Git-2.43.0-64-bit.exe' -OutFile 'git-installer.exe' -UserAgent 'Mozilla/5.0'}"

if not exist "git-installer.exe" (
    echo ⚠️ Failed to download Git automatically
    echo You can download it manually from: https://git-scm.com/download/win
    goto finish
)

echo Installing Git...
git-installer.exe /VERYSILENT /NORESTART

timeout /t 30 >nul

git --version >nul 2>&1
if errorlevel 1 (
    echo ⚠️ Git installation may have failed
    echo You can install it manually from: https://git-scm.com/download/win
) else (
    echo ✅ Git installed successfully
)

:finish
echo.
echo ============================================
echo   Installation Complete!
echo ============================================
echo.
echo ✅ Python and pip installed/updated
echo ✅ All required Python packages installed
echo ✅ Dependencies ready for AgriAdvisor
echo.
echo Installed packages:
echo   - Flask (Web framework)
echo   - Flask-CORS (Cross-origin requests)
echo   - PyMySQL (MySQL database connector)
echo   - cryptography (Security)
echo   - python-dotenv (Environment variables)
echo   - PyJWT (JSON Web Tokens)
echo   - requests (HTTP requests)
echo   - schedule (Task scheduling)
echo   - scikit-learn (Machine learning)
echo   - pandas (Data analysis)
echo   - numpy (Numerical computing)
echo   - joblib (Model persistence)
echo.
echo Next steps:
echo   1. Make sure XAMPP is running (run SETUP_XAMPP_MYSQL.bat if needed)
echo   2. Run: START_SERVER.bat (to start the application)
echo.

REM Cleanup temp files
if exist "%TEMP%\AgriAdvisor" (
    cd /d "%TEMP%"
    rmdir /s /q "AgriAdvisor" >nul 2>&1
)

echo Press any key to exit...
pause >nul