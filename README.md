# AgriAdvisor (v1.3.2)

Agricultural management web application with a Flask + MySQL backend and an HTML/Tailwind/JavaScript frontend.

---

## Features

- **Authentication**: Username/password login, Gmail OTP verification, password reset via OTP, and Google OAuth sign-in.
- **Crop Recommendation**: Soil, season, water availability, and budget-based crop suggestions with farming tips.
- **Crop Management**: Track crops, planting/harvest dates, farm area, and yield.
- **Irrigation Management**: Log irrigation schedules, water usage, duration, method, and cost.
- **Equipment Rental**: Book farming equipment with automatic expense logging, email confirmation receipts, and a daily return-reminder script.
- **Market Prices**: Live commodity prices via `data.gov.in` API with sample fallback data.
- **Government Schemes**: Curated list of Indian agricultural schemes and eligibility details.
- **Database Viewer & Additional Tools**: Admin viewer (`database_viewer.html`), Weather Forecast, Soil Analysis, Crop Disease Library, and Farm Analytics.

---

## Project Structure

```text
AgriAdvisor/
├── .env.example                       # Environment variables template (parent folder)
├── .env                               # Local environment variables (parent folder)
├── database_schema.sql                # Reference SQL schema
├── common_queries.sql                 # Reference SQL queries
└── agriadvisor_v1.3.2/
    ├── backend/
    │   ├── app_mysql.py                   # Main Flask application & API routes
    │   ├── config.py                      # Development / Production / Testing config
    │   ├── database.py                    # SQLAlchemy & MySQL DB initialization
    │   ├── models.py                      # 8 SQLAlchemy ORM models
    │   ├── crop_recommendation_helper.py  # Crop recommendation engine
    │   ├── equipment_reminder_scheduler.py# Daily equipment return reminder emails
    │   └── requirements.txt               # Core Python dependencies
    ├── frontend/                          # Static HTML/CSS/JS pages served by Flask
    ├── START_SERVER.bat                   # Windows launcher (checks MySQL & starts Flask)
    ├── SETUP_GUIDE.md                     # Quick setup notes
    └── README.md                          # This guide
```

> **Note:** `backend/config.py`, `backend/equipment_reminder_scheduler.py`, and `START_SERVER.bat` load `.env` directly from the parent `AgriAdvisor/.env` file.

---

## Prerequisites

- **Python 3.10+** (with `pip` and `Add Python to PATH` enabled)
- **MySQL 8+ / MariaDB** (e.g., via [XAMPP](https://www.apachefriends.org/))
- *(Optional)* Gmail App Password for OTP, booking receipts, and return reminders

---

## End-to-End Setup

1. **Start MySQL**
   - Open XAMPP Control Panel and start **MySQL** (and **Apache** if you want phpMyAdmin at `http://localhost/phpmyadmin`).
   - Default connection expects `localhost:3306`, user `root`, empty password.
   - `app_mysql.py` automatically creates the `agriadvisor` database and all 8 tables on startup.

2. **Install Python dependencies**
   ```bash
   cd agriadvisor_v1.3.2/backend
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` in the parent `AgriAdvisor/` folder and update your values:
   ```env
   FLASK_ENV=development
   DEBUG=True

   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=
   MYSQL_DATABASE=agriadvisor

   SMTP_SERVER=smtp.gmail.com
   SMTP_PORT=587
   SMTP_EMAIL=your-email@gmail.com
   SMTP_PASSWORD=your-gmail-app-password

   GOOGLE_CLIENT_ID=your-google-client-id

   SECRET_KEY=replace-with-a-random-32-plus-char-secret
   JWT_SECRET=replace-with-a-different-random-32-plus-char-secret
   JWT_EXPIRATION_HOURS=24

   DATA_GOV_API_KEY=your-data-gov-api-key
   CORS_ORIGINS=http://localhost:5000
   ```
   > **Note:** In `production` mode (`FLASK_ENV=production`), `SECRET_KEY` and `JWT_SECRET` must each be at least 32 characters, `SMTP_EMAIL` and `SMTP_PASSWORD` must be set, and wildcard `*` is disallowed in `CORS_ORIGINS`.

---

## How to Run the Project

### Method 1: Command Line (Recommended)
1. Make sure **MySQL** is running.
2. Start the Flask backend (which also serves the frontend):
   ```bash
   cd agriadvisor_v1.3.2/backend
   python app_mysql.py
   ```
3. Open **http://localhost:5000** in your browser.

### Method 2: Windows Batch Script (`START_SERVER.bat`)
1. Start **MySQL** in XAMPP Control Panel.
2. Ensure `.env` exists in the parent `AgriAdvisor/` folder.
3. Double-click `agriadvisor_v1.3.2/START_SERVER.bat` — it verifies Python, MySQL, and `.env`, starts `app_mysql.py`, and opens **http://localhost:5000** automatically.

### Optional: Equipment Return Reminder Scheduler
Run daily (via Task Scheduler or cron) to email users whose rented equipment is due tomorrow:
```bash
cd agriadvisor_v1.3.2/backend
python equipment_reminder_scheduler.py
```

---

## Database Tables (`models.py`)

| Table | Purpose |
|---|---|
| `users` | User accounts and credentials |
| `otps` | Email verification and password reset OTPs |
| `crops` | User crop tracking records |
| `irrigation_records` | Irrigation logs linked to users/crops |
| `farm_transactions` | Income/expense records (auto-logged on equipment booking) |
| `market_prices` | Commodity price records |
| `login_history` | Auth audit trail |
| `equipment_bookings` | Equipment rental bookings |

---

## Main API Endpoints (`backend/app_mysql.py`)

- `GET /api/health` — Server, DB, and SMTP status
- `POST /api/auth/check-user` — Check username/email availability
- `POST /api/auth/send-otp` & `POST /api/auth/verify-otp` — Email OTP verification
- `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/google-login` — Account auth (returns JWT)
- `POST /api/auth/forgot-password` & `POST /api/auth/reset-password` — Password reset via OTP
- `GET /api/user/profile` — Authenticated user profile
- `GET/POST /api/crops`, `PUT/DELETE /api/crops/<crop_id>` — Crop CRUD
- `GET/POST /api/irrigation` — Irrigation records
- `POST /api/crop-recommendation` — Soil/weather crop recommendations
- `POST /api/equipment/book` — Equipment booking + transaction + confirmation email
- `GET /api/market-prices` — Government API or fallback market prices
- `GET /api/government-schemes` — Agricultural schemes list
- `GET /api/admin/stats`, `/api/admin/users`, `/api/admin/otp`, `/api/admin/login-history` — Admin & database viewer endpoints

---

## Troubleshooting

- **`.env` not found / `START_SERVER.bat` exits**: Make sure `.env` exists in the parent `AgriAdvisor/` folder (copied from `.env.example`).
- **MySQL connection failed**: Ensure MySQL is running on port `3306` and `MYSQL_*` values in `.env` match your MySQL credentials.
- **Email / OTP not sending**: Gmail requires a 16-character **App Password** (with 2-Step Verification enabled) in `SMTP_PASSWORD`.
- **Port 5000 already in use**: Set `PORT=5001` in your environment or stop the conflicting process.
