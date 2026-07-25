# Database Management System (DBMS)

This folder contains database schemas, queries, and migration scripts for AgriAdvisor.

## Structure

```
DBMS/
├── schemas/           # Database schema definitions
├── queries/           # Common SQL queries
├── migrations/        # Database migration scripts
└── backups/          # Database backup files
```

## Files

### schemas/database_schema.sql
Complete PostgreSQL/MySQL database schema including:
- Users table
- Crops table
- Irrigation records
- Pest detections
- Market prices
- Farm transactions
- Weather data
- Soil analysis
- Government schemes
- Views and indexes

### queries/common_queries.sql
Pre-written SQL queries for:
- User management
- Crop operations
- Irrigation tracking
- Pest detection history
- Market price analysis
- Financial reports
- Weather data
- Dashboard statistics

## Setup

### PostgreSQL Setup

1. Install PostgreSQL:
```bash
# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# macOS
brew install postgresql
```

2. Create database:
```sql
CREATE DATABASE agriadvisor;
CREATE USER agriadvisor_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE agriadvisor TO agriadvisor_user;
```

3. Run schema:
```bash
psql -U agriadvisor_user -d agriadvisor -f DBMS/schemas/database_schema.sql
```

### MySQL Setup

1. Install MySQL:
```bash
# Ubuntu/Debian
sudo apt-get install mysql-server

# macOS
brew install mysql
```

2. Create database:
```sql
CREATE DATABASE agriadvisor;
CREATE USER 'agriadvisor_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON agriadvisor.* TO 'agriadvisor_user'@'localhost';
FLUSH PRIVILEGES;
```

3. Run schema:
```bash
mysql -u agriadvisor_user -p agriadvisor < DBMS/schemas/database_schema.sql
```

## Usage

### Connect from Python (Flask)

```python
import psycopg2  # For PostgreSQL
# or
import mysql.connector  # For MySQL

# PostgreSQL
conn = psycopg2.connect(
    host="localhost",
    database="agriadvisor",
    user="agriadvisor_user",
    password="your_password"
)

# MySQL
conn = mysql.connector.connect(
    host="localhost",
    database="agriadvisor",
    user="agriadvisor_user",
    password="your_password"
)

cursor = conn.cursor()
cursor.execute("SELECT * FROM users WHERE user_id = %s", (user_id,))
result = cursor.fetchone()
```

## Migration from JSON to Database

To migrate existing JSON data to database:

1. Export current localStorage data
2. Transform to SQL INSERT statements
3. Run migration script
4. Update backend to use database instead of JSON

## Backup

### PostgreSQL Backup
```bash
pg_dump -U agriadvisor_user agriadvisor > DBMS/backups/backup_$(date +%Y%m%d).sql
```

### MySQL Backup
```bash
mysqldump -u agriadvisor_user -p agriadvisor > DBMS/backups/backup_$(date +%Y%m%d).sql
```

## Restore

### PostgreSQL Restore
```bash
psql -U agriadvisor_user -d agriadvisor < DBMS/backups/backup_20260210.sql
```

### MySQL Restore
```bash
mysql -u agriadvisor_user -p agriadvisor < DBMS/backups/backup_20260210.sql
```

## Notes

- Currently, the application uses JSON-based storage (localStorage + files)
- This DBMS structure is ready for production deployment
- Switching to database will improve:
  - Data integrity
  - Concurrent access
  - Query performance
  - Scalability
  - Backup/restore capabilities
