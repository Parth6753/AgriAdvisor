# AgriAdvisor

AgriAdvisor is a full-stack agricultural management application built with Flask, MySQL, HTML, CSS, and JavaScript. It brings account management, crop planning, irrigation records, farm analytics, market prices, government scheme information, equipment booking, and weather tools into a single web interface.

## Features

- **User accounts:** Registration, login, OTP verification, password reset, and Google sign-in
- **Crop management:** Add, update, track, and remove crop records
- **Crop recommendations:** Input-based suggestions using soil, climate, season, water, and budget information
- **Irrigation tracking:** Record water usage, duration, irrigation method, and cost
- **Farm analytics:** Track income, expenses, crop activity, and irrigation data
- **Market prices:** Retrieve current commodity prices from `data.gov.in`, with fallback data
- **Government schemes:** Browse agricultural scheme categories and details
- **Equipment rental:** Create bookings, record associated expenses, and send email receipts
- **Weather and soil tools:** Access weather and soil-related pages
- **Database viewer:** Inspect application statistics and user activity
- **Notifications and reminders:** Send OTP emails, booking confirmations, and equipment return reminders
- **Multilingual UI:** English, Hindi, and Gujarati language options

## Technology Stack

| Area | Technology |
|---|---|
| Backend | Python, Flask, Flask-SQLAlchemy |
| Database | MySQL with SQLAlchemy; SQLite supported in testing configuration |
| Authentication | bcrypt, PyJWT |
| Email | Gmail-compatible SMTP |
| Frontend | HTML, CSS, JavaScript, Tailwind CSS |
| External data | data.gov.in APIs and OpenWeather integration points |

## Project Structure

```text
AgriAdvisor/
├── backend/
│   ├── app_mysql.py                    # Flask application and API routes
│   ├── config.py                       # Environment and application configuration
│   ├── database.py                     # Database initialization and connection helpers
│   ├── models.py                       # SQLAlchemy models
│   ├── crop_recommendation_helper.py   # Crop recommendation logic
│   ├── equipment_reminder_scheduler.py # Daily equipment return reminders
│   ├── requirements.txt                # Core dependencies
│   └── requirements_mysql.txt          # Expanded dependency set
├── frontend/
│   ├── index.html                      # Sign-in and registration entry point
│   ├── dashboard_simple.html           # Main dashboard
│   ├── crop_management.html
│   ├── crop_recommendation.html
│   ├── irrigation_management.html
│   ├── farm_analytics.html
│   ├── market_prices.html
│   ├── government_schemes.html
│   ├── equipment_rental.html
│   ├── weather_forecast.html
│   ├── soil_analysis.html
│   ├── crop_disease_library.html
│   └── database_viewer.html
├── START_SERVER.bat                    # Windows startup helper
└── README.md
```

## Prerequisites

- Python 3.10 or newer
- MySQL 8 or a compatible server such as MariaDB
- `pip`
- Optional: Gmail account with an App Password for email delivery
- Optional: API credentials for market-price, weather, and Google sign-in features

## Configuration

The backend loads environment variables from a `.env` file in the **parent directory of the repository**. For example, if the repository is cloned to `C:\projects\AgriAdvisor` or `/projects/AgriAdvisor`, create `C:\projects\.env` or `/projects/.env`.

Create the file with values similar to:

```env
FLASK_ENV=development
DEBUG=True
PORT=5000

MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=
MYSQL_DATABASE=agriadvisor

SECRET_KEY=replace-with-a-long-random-secret
JWT_SECRET=replace-with-another-long-random-secret
JWT_EXPIRATION_HOURS=24

SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_EMAIL=your-email@gmail.com
SMTP_PASSWORD=your-gmail-app-password

GOOGLE_CLIENT_ID=your-google-client-id
DATA_GOV_API_KEY=your-data-gov-api-key
WEATHER_API_KEY=your-openweather-api-key
CORS_ORIGINS=http://localhost:5000
```

For production, set `FLASK_ENV=production`. Production configuration requires non-empty secrets of at least 32 characters, SMTP credentials, and explicit CORS origins without `*`.

## Installation and Running

### 1. Start MySQL

Start MySQL on port `3306`, or update `MYSQL_HOST`, `MYSQL_PORT`, and the credentials in `.env`. The application creates the configured database and tables during startup.

### 2. Install dependencies

From the repository root:

```bash
python -m pip install -r backend/requirements.txt
```

### 3. Configure environment variables

Create `.env` in the parent directory of the repository and add the required values described above.

### 4. Start the application

```bash
cd backend
python app_mysql.py
```

Then open <http://localhost:5000>.

The Flask server also serves the static frontend, so no separate frontend server is required.

### Windows

With MySQL running, double-click `START_SERVER.bat` or run it from Command Prompt:

```bat
START_SERVER.bat
```

The script checks the Python installation, MySQL port, parent `.env` file, database connection, Flask server, and then opens the application in the default browser.

## Optional Services

### Equipment return reminders

Run the reminder scheduler manually or schedule it daily with Windows Task Scheduler or cron:

```bash
cd backend
python equipment_reminder_scheduler.py
```

It notifies users about equipment expected to be returned the next day.

### Testing configuration

The testing configuration uses an in-memory SQLite database instead of MySQL:

```bash
FLASK_ENV=testing python backend/app_mysql.py
```

## API Overview

| Endpoint | Methods | Purpose |
|---|---|---|
| `/api/health` | `GET` | Health and database status |
| `/api/auth/*` | `POST` | Registration, login, OTP, password reset, and Google login |
| `/api/user/profile` | `GET` | Authenticated user profile |
| `/api/crops` | `GET`, `POST` | List or create crop records |
| `/api/crops/<crop_id>` | `PUT`, `DELETE` | Update or delete a crop |
| `/api/irrigation` | `GET`, `POST` | List or create irrigation records |
| `/api/transactions` | `GET`, `POST`, `DELETE` | Farm income and expense records |
| `/api/crop-recommendation` | `POST` | Generate crop recommendations |
| `/api/equipment/book` | `POST` | Create an equipment booking |
| `/api/market-prices` | `GET` | Market commodity prices |
| `/api/government-schemes` | `GET` | Government scheme information |
| `/api/admin/stats` | `GET` | Database overview |
| `/api/admin/users` | `GET` | User records |
| `/api/admin/otp` | `GET` | OTP records |
| `/api/admin/login-history` | `GET` | Login activity |

Most account and farm operations require a JWT bearer token.

## Database Models

- `User`
- `OTP`
- `Crop`
- `IrrigationRecord`
- `FarmTransaction`
- `MarketPrice`
- `LoginHistory`
- `EquipmentBooking`
- `GovernmentScheme`

Tables are created automatically by SQLAlchemy when `app_mysql.py` initializes the application.

## Troubleshooting

- **Database connection failed:** Confirm that MySQL is running and that `MYSQL_*` values in the parent `.env` file are correct.
- **Port 5000 is unavailable:** Set `PORT` to another value, then open the matching URL.
- **OTP or booking email is not sent:** Configure `SMTP_EMAIL` and `SMTP_PASSWORD`, and use a Gmail App Password instead of the normal account password.
- **Environment variables are ignored:** Confirm `.env` is in the parent directory of the repository, not inside `backend/`.
- **Google sign-in is unavailable:** Set a valid `GOOGLE_CLIENT_ID` in the environment and in the frontend configuration.
- **Market prices use fallback data:** Configure `DATA_GOV_API_KEY` or verify network access to the external API.

## Contributing

1. Create a feature branch.
2. Make focused code or documentation changes.
3. Test the affected Flask routes and frontend pages locally.
4. Open a pull request with setup or behavior changes clearly described.
