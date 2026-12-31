-- AgriAdvisor Database Schema (MySQL 8+ / MariaDB Compatible)
-- Aligned with backend/models.py

CREATE DATABASE IF NOT EXISTS agriadvisor
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE agriadvisor;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    phone VARCHAR(15),
    full_name VARCHAR(100),
    location VARCHAR(100),
    is_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP NULL DEFAULT NULL,
    INDEX idx_users_username (username),
    INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. OTPs Table
CREATE TABLE IF NOT EXISTS otps (
    otp_id INT AUTO_INCREMENT PRIMARY KEY,
    identifier VARCHAR(100) NOT NULL,
    otp_code VARCHAR(10) NOT NULL,
    purpose VARCHAR(50) DEFAULT 'verification',
    attempts INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at DATETIME NOT NULL,
    is_used BOOLEAN DEFAULT FALSE,
    INDEX idx_otps_identifier (identifier)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Crops Table
CREATE TABLE IF NOT EXISTS crops (
    crop_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    crop_name VARCHAR(100) NOT NULL,
    crop_type VARCHAR(50) NOT NULL,
    farm_area DECIMAL(10, 2) NOT NULL,
    planting_date DATE NOT NULL,
    harvest_date DATE NOT NULL,
    expected_yield DECIMAL(10, 2),
    actual_yield DECIMAL(10, 2),
    status VARCHAR(20) DEFAULT 'active',
    location VARCHAR(200),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_crops_user (user_id),
    CONSTRAINT fk_crops_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Irrigation Records Table
CREATE TABLE IF NOT EXISTS irrigation_records (
    irrigation_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    crop_id INT NULL,
    crop_name VARCHAR(100) NOT NULL,
    irrigation_date DATE NOT NULL,
    water_used DECIMAL(10, 2) NOT NULL,
    duration INT NOT NULL,
    method VARCHAR(50),
    cost DECIMAL(10, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_irrigation_user (user_id),
    INDEX idx_irrigation_crop (crop_id),
    CONSTRAINT fk_irrigation_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_irrigation_crop FOREIGN KEY (crop_id) REFERENCES crops(crop_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Farm Transactions Table
CREATE TABLE IF NOT EXISTS farm_transactions (
    transaction_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    transaction_type VARCHAR(20) NOT NULL,
    category VARCHAR(50) NOT NULL,
    amount DECIMAL(10, 2) NOT NULL,
    transaction_date DATE NOT NULL,
    description TEXT,
    auto_generated BOOLEAN DEFAULT FALSE,
    source_id INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_transactions_user (user_id),
    CONSTRAINT fk_transactions_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Market Prices Table
CREATE TABLE IF NOT EXISTS market_prices (
    price_id INT AUTO_INCREMENT PRIMARY KEY,
    commodity VARCHAR(100) NOT NULL,
    category VARCHAR(50),
    state VARCHAR(50) NOT NULL,
    market VARCHAR(100),
    price DECIMAL(10, 2) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    price_date DATE NOT NULL,
    source VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_market_prices_commodity (commodity),
    INDEX idx_market_prices_state (state),
    INDEX idx_market_prices_date (price_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Login History Table
CREATE TABLE IF NOT EXISTS login_history (
    history_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    email VARCHAR(100),
    username VARCHAR(50),
    action VARCHAR(50) NOT NULL,
    success BOOLEAN DEFAULT TRUE,
    ip_address VARCHAR(50),
    user_agent VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_login_history_created (created_at),
    CONSTRAINT fk_login_history_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Equipment Bookings Table
CREATE TABLE IF NOT EXISTS equipment_bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    equipment_name VARCHAR(100) NOT NULL,
    start_date DATE NOT NULL,
    return_date DATE NOT NULL,
    num_days INT NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    address TEXT NOT NULL,
    phone VARCHAR(15) NOT NULL,
    email VARCHAR(100) NOT NULL,
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_bookings_user (user_id),
    CONSTRAINT fk_bookings_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================================
-- Optional / Extended Reference Tables
-- ============================================================================

-- Pest Detection Records Table
CREATE TABLE IF NOT EXISTS pest_detections (
    detection_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    crop_id INT NULL,
    pest_name VARCHAR(100) NOT NULL,
    pest_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    confidence DECIMAL(5, 2) NOT NULL,
    image_path VARCHAR(255),
    detection_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    treatment_applied BOOLEAN DEFAULT FALSE,
    notes TEXT,
    INDEX idx_pest_user (user_id),
    CONSTRAINT fk_pest_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_pest_crop FOREIGN KEY (crop_id) REFERENCES crops(crop_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Weather Data Table
CREATE TABLE IF NOT EXISTS weather_data (
    weather_id INT AUTO_INCREMENT PRIMARY KEY,
    location VARCHAR(100) NOT NULL,
    date DATE NOT NULL,
    temperature DECIMAL(5, 2),
    humidity DECIMAL(5, 2),
    rainfall DECIMAL(10, 2),
    wind_speed DECIMAL(5, 2),
    conditions VARCHAR(50),
    forecast_data JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_weather_location (location, date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Soil Analysis Table
CREATE TABLE IF NOT EXISTS soil_analysis (
    analysis_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    location VARCHAR(100),
    ph_level DECIMAL(4, 2),
    nitrogen DECIMAL(10, 2),
    phosphorus DECIMAL(10, 2),
    potassium DECIMAL(10, 2),
    organic_matter DECIMAL(5, 2),
    analysis_date DATE NOT NULL,
    recommendations TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_soil_user (user_id),
    CONSTRAINT fk_soil_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Government Schemes Table
CREATE TABLE IF NOT EXISTS government_schemes (
    scheme_id INT AUTO_INCREMENT PRIMARY KEY,
    scheme_name VARCHAR(200) NOT NULL,
    scheme_type VARCHAR(50) NOT NULL,
    description TEXT,
    eligibility TEXT,
    benefits TEXT,
    application_process TEXT,
    state VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    start_date DATE,
    end_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- User Scheme Applications Table
CREATE TABLE IF NOT EXISTS scheme_applications (
    application_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    scheme_id INT NOT NULL,
    application_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    documents JSON,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_applications_user (user_id),
    CONSTRAINT fk_applications_user FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    CONSTRAINT fk_applications_scheme FOREIGN KEY (scheme_id) REFERENCES government_schemes(scheme_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ============================================================================
-- Summary Views
-- ============================================================================

CREATE OR REPLACE VIEW user_crop_summary AS
SELECT
    u.user_id,
    u.username,
    COUNT(c.crop_id) AS total_crops,
    SUM(c.farm_area) AS total_area,
    COUNT(CASE WHEN c.status = 'active' THEN 1 END) AS active_crops
FROM users u
LEFT JOIN crops c ON u.user_id = c.user_id
GROUP BY u.user_id, u.username;

CREATE OR REPLACE VIEW user_irrigation_summary AS
SELECT
    u.user_id,
    u.username,
    COUNT(ir.irrigation_id) AS total_irrigations,
    SUM(ir.water_used) AS total_water_used,
    SUM(ir.cost) AS total_cost
FROM users u
LEFT JOIN irrigation_records ir ON u.user_id = ir.user_id
GROUP BY u.user_id, u.username;

CREATE OR REPLACE VIEW user_financial_summary AS
SELECT
    u.user_id,
    u.username,crops
    SUM(CASE WHEN ft.transaction_type = 'income' THEN ft.amount ELSE 0 END) AS total_income,
    SUM(CASE WHEN ft.transaction_type = 'expense' THEN ft.amount ELSE 0 END) AS total_expenses,
    SUM(CASE WHEN ft.transaction_type = 'income' THEN ft.amount ELSE -ft.amount END) AS net_profit
FROM users u
LEFT JOIN farm_transactions ft ON u.user_id = ft.user_id
GROUP BY u.user_id, u.username;
