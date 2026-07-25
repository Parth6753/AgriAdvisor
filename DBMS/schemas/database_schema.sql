-- AgriAdvisor Database Schema
-- PostgreSQL / MySQL Compatible

-- Users Table
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    phone VARCHAR(15),
    location VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

-- Crops Table
CREATE TABLE IF NOT EXISTS crops (
    crop_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    crop_name VARCHAR(100) NOT NULL,
    crop_type VARCHAR(50) NOT NULL,
    farm_area DECIMAL(10,2) NOT NULL,
    planting_date DATE NOT NULL,
    harvest_date DATE NOT NULL,
    expected_yield DECIMAL(10,2),
    actual_yield DECIMAL(10,2),
    status VARCHAR(20) DEFAULT 'active',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Irrigation Records Table
CREATE TABLE IF NOT EXISTS irrigation_records (
    irrigation_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    crop_id INTEGER REFERENCES crops(crop_id) ON DELETE CASCADE,
    irrigation_date DATE NOT NULL,
    water_used DECIMAL(10,2) NOT NULL,
    duration INTEGER NOT NULL,
    method VARCHAR(50),
    cost DECIMAL(10,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Pest Detection Records Table
CREATE TABLE IF NOT EXISTS pest_detections (
    detection_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    crop_id INTEGER REFERENCES crops(crop_id) ON DELETE SET NULL,
    pest_name VARCHAR(100) NOT NULL,
    pest_type VARCHAR(50) NOT NULL,
    severity VARCHAR(20) NOT NULL,
    confidence DECIMAL(5,2) NOT NULL,
    image_path VARCHAR(255),
    detection_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    treatment_applied BOOLEAN DEFAULT FALSE,
    notes TEXT
);

-- Market Prices Table
CREATE TABLE IF NOT EXISTS market_prices (
    price_id SERIAL PRIMARY KEY,
    commodity VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,
    state VARCHAR(50) NOT NULL,
    market VARCHAR(100),
    price DECIMAL(10,2) NOT NULL,
    unit VARCHAR(20) NOT NULL,
    price_date DATE NOT NULL,
    source VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Farm Analytics Table
CREATE TABLE IF NOT EXISTS farm_transactions (
    transaction_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    transaction_type VARCHAR(20) NOT NULL,
    category VARCHAR(50) NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    transaction_date DATE NOT NULL,
    description TEXT,
    auto_generated BOOLEAN DEFAULT FALSE,
    source_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Weather Data Table
CREATE TABLE IF NOT EXISTS weather_data (
    weather_id SERIAL PRIMARY KEY,
    location VARCHAR(100) NOT NULL,
    date DATE NOT NULL,
    temperature DECIMAL(5,2),
    humidity DECIMAL(5,2),
    rainfall DECIMAL(10,2),
    wind_speed DECIMAL(5,2),
    conditions VARCHAR(50),
    forecast_data JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Soil Analysis Table
CREATE TABLE IF NOT EXISTS soil_analysis (
    analysis_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    location VARCHAR(100),
    ph_level DECIMAL(4,2),
    nitrogen DECIMAL(10,2),
    phosphorus DECIMAL(10,2),
    potassium DECIMAL(10,2),
    organic_matter DECIMAL(5,2),
    analysis_date DATE NOT NULL,
    recommendations TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Government Schemes Table
CREATE TABLE IF NOT EXISTS government_schemes (
    scheme_id SERIAL PRIMARY KEY,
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
);

-- User Scheme Applications Table
CREATE TABLE IF NOT EXISTS scheme_applications (
    application_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id) ON DELETE CASCADE,
    scheme_id INTEGER REFERENCES government_schemes(scheme_id) ON DELETE CASCADE,
    application_date DATE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    documents JSONB,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create Indexes for Performance
CREATE INDEX idx_crops_user ON crops(user_id);
CREATE INDEX idx_irrigation_user ON irrigation_records(user_id);
CREATE INDEX idx_irrigation_crop ON irrigation_records(crop_id);
CREATE INDEX idx_pest_user ON pest_detections(user_id);
CREATE INDEX idx_transactions_user ON farm_transactions(user_id);
CREATE INDEX idx_market_prices_date ON market_prices(price_date);
CREATE INDEX idx_weather_location ON weather_data(location, date);
CREATE INDEX idx_soil_user ON soil_analysis(user_id);
CREATE INDEX idx_applications_user ON scheme_applications(user_id);

-- Create Views for Common Queries
CREATE OR REPLACE VIEW user_crop_summary AS
SELECT 
    u.user_id,
    u.username,
    COUNT(c.crop_id) as total_crops,
    SUM(c.farm_area) as total_area,
    COUNT(CASE WHEN c.status = 'active' THEN 1 END) as active_crops
FROM users u
LEFT JOIN crops c ON u.user_id = c.user_id
GROUP BY u.user_id, u.username;

CREATE OR REPLACE VIEW user_irrigation_summary AS
SELECT 
    u.user_id,
    u.username,
    COUNT(ir.irrigation_id) as total_irrigations,
    SUM(ir.water_used) as total_water_used,
    SUM(ir.cost) as total_cost
FROM users u
LEFT JOIN irrigation_records ir ON u.user_id = ir.user_id
GROUP BY u.user_id, u.username;

CREATE OR REPLACE VIEW user_financial_summary AS
SELECT 
    u.user_id,
    u.username,
    SUM(CASE WHEN ft.transaction_type = 'income' THEN ft.amount ELSE 0 END) as total_income,
    SUM(CASE WHEN ft.transaction_type = 'expense' THEN ft.amount ELSE 0 END) as total_expenses,
    SUM(CASE WHEN ft.transaction_type = 'income' THEN ft.amount ELSE -ft.amount END) as net_profit
FROM users u
LEFT JOIN farm_transactions ft ON u.user_id = ft.user_id
GROUP BY u.user_id, u.username;
