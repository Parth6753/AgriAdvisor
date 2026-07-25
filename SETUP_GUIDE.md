# AgriAdvisor - Setup Guide

## Quick Start (Recommended)

For first-time setup, run this single command as **Administrator**:

```batch
COMPLETE_SETUP.bat
```

This will automatically:
- Install XAMPP (Apache + MySQL + PHP)
- Install Python and all dependencies
- Configure the database
- Set up the complete environment
- Start the application

**Total time: 10-15 minutes**

---

## Manual Setup (Step by Step)

If you prefer to set up components individually:

### Step 1: Install XAMPP & MySQL
```batch
SETUP_XAMPP_MYSQL.bat
```
- Downloads and installs XAMPP
- Configures MySQL database
- Creates 'agriadvisor' database
- Sets up .env configuration

### Step 2: Install Dependencies
```batch
INSTALL_DEPENDENCIES.bat
```
- Installs Python (if not present)
- Installs all required Python packages
- Optionally installs Git

### Step 3: Start Application
```batch
START_SERVER.bat
```
- Checks all prerequisites
- Tests database connection
- Starts the Flask server
- Opens website in browser

---

## System Requirements

- **OS**: Windows 10 or later
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 3GB free space
- **Internet**: Required for initial setup
- **Privileges**: Administrator access required

---

## Setup Files Overview

| File | Purpose | When to Use |
|------|---------|-------------|
| `COMPLETE_SETUP.bat` | Full automated setup | First time setup |
| `SETUP_XAMPP_MYSQL.bat` | XAMPP & database only | Database issues |
| `INSTALL_DEPENDENCIES.bat` | Python packages only | Missing packages |
| `START_SERVER.bat` | Start application | Daily use |

---

## Troubleshooting

### Common Issues

**1. "Access Denied" Error**
- Right-click the .bat file
- Select "Run as administrator"

**2. "Python not found"**
- Run `INSTALL_DEPENDENCIES.bat`
- Or download Python from python.org

**3. "MySQL connection failed"**
- Open XAMPP Control Panel
- Start Apache and MySQL services
- Check if port 3306 is free

**4. "Port 80 already in use"**
- Close Skype or other programs using port 80
- Or change Apache port in XAMPP config

**5. Website not loading**
- Check if Flask server started (look for error messages)
- Try http://localhost:5000 directly
- Check Windows Firewall settings

### Manual Database Setup

If automatic database creation fails:

1. Open phpMyAdmin: http://localhost/phpmyadmin
2. Create database named `agriadvisor`
3. Import schema from `DBMS/schemas/database_schema.sql`

### Reset Everything

To start fresh:
1. Uninstall XAMPP from Control Panel
2. Delete `C:\xampp` folder
3. Run `COMPLETE_SETUP.bat` again

---

## Daily Usage

After initial setup, you only need:

1. **Start XAMPP** (if not running)
   - Open XAMPP Control Panel
   - Start Apache and MySQL

2. **Start Application**
   ```batch
   START_SERVER.bat
   ```

3. **Access Website**
   - http://localhost:5000

---

## Useful Links

- **Application**: http://localhost:5000
- **Database Admin**: http://localhost/phpmyadmin
- **XAMPP Dashboard**: http://localhost
- **XAMPP Control**: C:\xampp\xampp-control.exe

---

## Support

If you encounter issues:

1. Check error messages in the command window
2. Verify all services are running in XAMPP Control Panel
3. Check Windows Firewall and antivirus settings
4. Ensure you have administrator privileges
5. Try running setup scripts one by one instead of COMPLETE_SETUP.bat

---

## What Gets Installed

### XAMPP Components
- Apache Web Server (Port 80)
- MySQL Database (Port 3306)
- PHP (Latest version)
- phpMyAdmin (Database management)

### Python Packages
- Flask (Web framework)
- Flask-CORS (Cross-origin requests)
- PyMySQL (MySQL connector)
- cryptography (Security)
- python-dotenv (Environment variables)
- PyJWT (Authentication)
- requests (HTTP client)
- schedule (Task scheduling)
- scikit-learn (Machine learning)
- pandas (Data analysis)
- numpy (Numerical computing)
- joblib (Model persistence)

### Optional
- Git (Version control)
- Node.js (Future features)

---

*Last updated: February 2026*