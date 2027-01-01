# AgriAdvisor

Full-stack agricultural management web application powered by **Flask**, **MySQL (Railway)**, **live weather & market data**, and a **trained RandomForest ML model**, deployed on **Vercel**.

**Live Demo:** https://agri-advisor-my.vercel.app

---

## Key Features

- **Authentication & Security**
  - Username/password login, Gmail 6-digit OTP verification, password reset via OTP, and **Google OAuth** sign-in (`GOOGLE_CLIENT_ID` loaded dynamically from `/api/auth/config`).
  - Auto-login and redirect to dashboard immediately after successful registration.
  - Stateless **JWT** (`HS256`) authentication with **`bcrypt`** password hashing.
- **ML-Powered Crop Recommendation**
  - Trained **`RandomForestClassifier`** (1,400 rows, **13 crops**, **98.93% test & 5-fold CV accuracy**).
  - Exported to a compact **80.9 KB** JSON tree ensemble (`backend/ml/crop_model.json`) for fast, zero-dependency pure-Python inference on Vercel.
  - Enriched with **real-time weather** from **Open-Meteo** (no API key required) and **live market prices** from `data.gov.in` / MySQL cache.
- **Live Market Prices**: Fetches daily mandi prices from `data.gov.in` (AGMARKNET), caches records in MySQL, and falls back to database/sample data if unavailable.
- **Farm Analytics (MySQL-Backed)**: Add, view, and delete real income/expense transactions (including equipment rental bookings) with live KPI cards (`Total Revenue`, `Total Expenses`, `Net Profit`, `ROI`), interactive charts, and PDF export.
- **Crop & Irrigation Management**: Track crops, planting/harvest dates, yields, water usage, irrigation methods, and costs.
- **Equipment Rental**: Book farming equipment with automatic transaction logging, email confirmation receipts, and a daily return-reminder script.
- **Government Schemes**: Active Indian agricultural schemes loaded from `data.gov.in` (optional), MySQL `government_schemes`, or a curated active list.
- **Multi-Language UI**: Complete translations across **English (`EN`)**, **Hindi (`हिं`)**, and **Gujarati (`ગુ`)**.
- **Additional Tools**: Weather Forecast (Open-Meteo), Soil Analysis, Crop Disease Library, and Admin Database Viewer.

---

## Tech Stack

- **Backend:** Python 3.11+, Flask 3, Flask-CORS, Flask-SQLAlchemy, PyMySQL, PyJWT, bcrypt, email-validator
- **Machine Learning:** scikit-learn (training), pure-Python RandomForest JSON inference (production)
- **Database:** MySQL 8+ (local XAMPP/MySQL locally, **Railway MySQL** in production)
- **Frontend:** HTML5, Tailwind CSS, Vanilla JavaScript, Chart.js, jsPDF
- **External APIs:** Open-Meteo (live weather, no key), `data.gov.in` AGMARKNET (mandi prices), Google OAuth 2.0, Gmail SMTP
- **Deployment:** Vercel (native Flask runtime via `pyproject.toml`) + Railway (managed MySQL)

---

## Project Structure

```text
AgriAdvisor/
├── backend/
│   ├── __init__.py                    # Marks backend as a Python package
│   ├── app_mysql.py                   # Main Flask app & REST API routes
│   ├── config.py                      # Dev / Prod / Test config & DATABASE_URL/SSL support
│   ├── database.py                    # SQLAlchemy init (cloud-DB safe on Vercel)
│   ├── models.py                      # 9 SQLAlchemy ORM models
│   ├── crop_recommendation_helper.py  # Open-Meteo weather + pure-Python RF inference
│   ├── equipment_reminder_scheduler.py# Daily equipment return reminder emails
│   ├── requirements.txt               # Core backend dependencies
│   └── ml/
│       ├── Crop_recommendation.csv    # Training dataset (1,400 rows, 13 crops)
│       ├── train_crop_model.py        # Trains RF model & exports joblib + JSON
│       ├── crop_model.joblib          # Trained scikit-learn artifact
│       └── crop_model.json            # 80.9 KB pure-Python inference model
├── frontend/                          # HTML/CSS/JS pages & languages/{en,hi,gu}.json
├── database_schema.sql                # MySQL 8+ reference schema & summary views
├── pyproject.toml                     # Vercel entrypoint (backend.app_mysql:app) & dependencies
├── requirements.txt                   # Root Python dependencies
├── START_SERVER.bat                   # Local Windows launcher
├── .env.example                       # Environment variables template
└── README.md
```

---

## Local Setup & Running

### 1. Prerequisites
- **Python 3.11+** (`pip` included)
- **MySQL 8+ / MariaDB** (local XAMPP/MySQL Server, or a cloud MySQL URI from Railway)

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` in the **project root** and update your values:

```env
FLASK_ENV=development
DEBUG=False

# Option A: Cloud MySQL URI (e.g., Railway public URL)
# DATABASE_URL=mysql://user:password@host:port/database
# MYSQL_SSL=true

# Option B: Individual MySQL settings (local)
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your-mysql-password
MYSQL_DATABASE=agriadvisor

# Gmail SMTP (16-char App Password required for OTP & receipts)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_EMAIL=agriadvisor55@gmail.com
SMTP_PASSWORD=your-google-app-password

# Google OAuth 2.0 Client ID
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com

# Security (use two different 32+ char random strings)
SECRET_KEY=replace-with-random-32-plus-char-secret
JWT_SECRET=replace-with-different-32-plus-char-secret
JWT_EXPIRATION_HOURS=24

# Live Market Prices API (free key from data.gov.in)
DATA_GOV_API_KEY=your-data-gov-api-key
# Optional live schemes dataset resource ID on data.gov.in
# DATA_GOV_SCHEMES_RESOURCE_ID=

CORS_ORIGINS=http://localhost:5000
```

> `WEATHER_API_KEY` is optional and not required — live weather uses **Open-Meteo**.

### 4. Run Locally
- **Command line:**
  ```bash
  cd backend
  python app_mysql.py
  ```
- **Windows shortcut:** Double-click `START_SERVER.bat`.

Open **http://localhost:5000** in your browser. All 9 database tables are created automatically on startup (`db.create_all()`).

### Optional: Retrain the ML Model
```bash
cd backend/ml
python train_crop_model.py
```
Requires `scikit-learn`, `pandas`, `numpy`, and `joblib` locally (not required on Vercel).

### Optional: Equipment Return Reminder Scheduler
```bash
cd backend
python equipment_reminder_scheduler.py
```

---

## Deploying to Vercel + Railway

1. Create a **MySQL** service on **Railway** (or Aiven / TiDB Cloud) and copy its **public** connection string (`MYSQL_PUBLIC_URL`, not `*.railway.internal`).
2. Push this repository to GitHub (`.env` is gitignored).
3. Import the repository into **Vercel** — it reads `pyproject.toml` automatically (`entrypoint = "backend.app_mysql:app"` and `[project].dependencies`).
4. Add your environment variables in **Vercel → Settings → Environment Variables**:
   - `FLASK_ENV=production`
   - `DATABASE_URL=<public MySQL URL>`
   - `MYSQL_SSL=true`
   - `SECRET_KEY`, `JWT_SECRET` (32+ chars each)
   - `SMTP_SERVER`, `SMTP_PORT`, `SMTP_EMAIL`, `SMTP_PASSWORD`
   - `GOOGLE_CLIENT_ID`, `DATA_GOV_API_KEY`
   - `CORS_ORIGINS=https://your-app.vercel.app`
5. In **Google Cloud Console → Credentials**, add your live domain:
   - Authorized JavaScript origin: `https://your-app.vercel.app`
   - Authorized redirect URI: `https://your-app.vercel.app/index.html`
6. Verify deployment at `https://your-app.vercel.app/api/health`.

---

## Database Tables (`backend/models.py`)

| Table | Purpose |
|---|---|
| `users` | User accounts and authentication credentials |
| `otps` | Email verification and password reset OTP codes |
| `crops` | User crop tracking records |
| `irrigation_records` | Irrigation logs linked to users/crops |
| `farm_transactions` | Real income & expense records (auto-logged on equipment bookings) |
| `market_prices` | Cached commodity prices from `data.gov.in` |
| `login_history` | Authentication audit trail |
| `equipment_bookings` | Equipment rental bookings |
| `government_schemes` | Active farmer schemes |

---

## API Endpoints (`backend/app_mysql.py`)

| Endpoint | Method(s) | Description |
|---|---|---|
| `/api/health` | `GET` | Server, database, and SMTP status |
| `/api/auth/config` | `GET` | Public `GOOGLE_CLIENT_ID` config for frontend |
| `/api/auth/check-user` | `POST` | Check username/email availability |
| `/api/auth/send-otp`, `/api/auth/verify-otp` | `POST` | Gmail OTP verification |
| `/api/auth/register`, `/api/auth/login`, `/api/auth/google-login` | `POST` | Auth routes (returns JWT + user) |
| `/api/auth/forgot-password`, `/api/auth/reset-password` | `POST` | OTP-based password reset |
| `/api/user/profile` | `GET` | Authenticated user profile |
| `/api/crops`, `/api/crops/<crop_id>` | `GET`, `POST`, `PUT`, `DELETE` | Crop CRUD (JWT) |
| `/api/irrigation` | `GET`, `POST` | Irrigation records (JWT) |
| `/api/transactions`, `/api/transactions/<transaction_id>` | `GET`, `POST`, `DELETE` | Real Farm Analytics transactions (JWT) |
| `/api/crop-recommendation` | `POST` | ML predictions + live weather & prices (JWT) |
| `/api/equipment/book` | `POST` | Equipment booking + transaction + receipt email (JWT) |
| `/api/market-prices` | `GET` | Live `data.gov.in` / MySQL / sample prices |
| `/api/government-schemes` | `GET` | Active government schemes |
| `/api/admin/stats`, `/api/admin/users`, `/api/admin/otp`, `/api/admin/login-history` | `GET` | Database viewer endpoints |

---

## Troubleshooting

- **`redirect_uri_mismatch` on Google Sign-In**: Make sure `GOOGLE_CLIENT_ID` in Vercel matches the OAuth client ID in Google Cloud Console where your `https://<domain>/index.html` redirect URI is registered.
- **`database: "disconnected"` on `/api/health`**: Use Railway's **public** proxy URL (`*.proxy.rlwy.net`), never `*.railway.internal`, and verify `MYSQL_SSL=true`.
- **`ModuleNotFoundError` on Vercel**: Ensure all runtime packages are listed in `[project].dependencies` inside `pyproject.toml` (Vercel reads `pyproject.toml` instead of `requirements.txt` when present).
- **OTP / booking emails failing**: Use a 16-character Gmail **App Password** (with 2-Step Verification enabled) in `SMTP_PASSWORD`.
