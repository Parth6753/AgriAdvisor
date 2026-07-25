-- Common SQL Queries for AgriAdvisor

-- ============================================================================
-- USER QUERIES
-- ============================================================================

-- Get user profile with statistics
SELECT 
    u.*,
    COUNT(DISTINCT c.crop_id) as total_crops,
    SUM(c.farm_area) as total_farm_area,
    COUNT(DISTINCT ir.irrigation_id) as total_irrigations
FROM users u
LEFT JOIN crops c ON u.user_id = c.user_id
LEFT JOIN irrigation_records ir ON u.user_id = ir.user_id
WHERE u.user_id = ?
GROUP BY u.user_id;

-- Get active users
SELECT * FROM users WHERE is_active = TRUE ORDER BY last_login DESC;

-- ============================================================================
-- CROP QUERIES
-- ============================================================================

-- Get all crops for a user
SELECT * FROM crops WHERE user_id = ? ORDER BY planting_date DESC;

-- Get active crops
SELECT * FROM crops WHERE user_id = ? AND status = 'active' ORDER BY harvest_date ASC;

-- Get crops ready for harvest (within 7 days)
SELECT * FROM crops 
WHERE user_id = ? 
AND status = 'active' 
AND harvest_date BETWEEN CURRENT_DATE AND CURRENT_DATE + INTERVAL '7 days'
ORDER BY harvest_date ASC;

-- Get crop statistics by type
SELECT 
    crop_type,
    COUNT(*) as count,
    SUM(farm_area) as total_area,
    AVG(expected_yield) as avg_expected_yield,
    AVG(actual_yield) as avg_actual_yield
FROM crops
WHERE user_id = ?
GROUP BY crop_type;

-- ============================================================================
-- IRRIGATION QUERIES
-- ============================================================================

-- Get irrigation records for a user
SELECT 
    ir.*,
    c.crop_name,
    c.crop_type
FROM irrigation_records ir
JOIN crops c ON ir.crop_id = c.crop_id
WHERE ir.user_id = ?
ORDER BY ir.irrigation_date DESC;

-- Get irrigation summary by crop
SELECT 
    c.crop_name,
    COUNT(ir.irrigation_id) as irrigation_count,
    SUM(ir.water_used) as total_water,
    SUM(ir.cost) as total_cost,
    AVG(ir.water_used) as avg_water_per_irrigation
FROM crops c
LEFT JOIN irrigation_records ir ON c.crop_id = ir.crop_id
WHERE c.user_id = ?
GROUP BY c.crop_id, c.crop_name;

-- Get monthly irrigation statistics
SELECT 
    DATE_TRUNC('month', irrigation_date) as month,
    COUNT(*) as irrigation_count,
    SUM(water_used) as total_water,
    SUM(cost) as total_cost
FROM irrigation_records
WHERE user_id = ?
GROUP BY DATE_TRUNC('month', irrigation_date)
ORDER BY month DESC;

-- ============================================================================
-- PEST DETECTION QUERIES
-- ============================================================================

-- Get pest detection history
SELECT 
    pd.*,
    c.crop_name
FROM pest_detections pd
LEFT JOIN crops c ON pd.crop_id = c.crop_id
WHERE pd.user_id = ?
ORDER BY pd.detection_date DESC;

-- Get pest statistics
SELECT 
    pest_name,
    pest_type,
    COUNT(*) as detection_count,
    AVG(confidence) as avg_confidence,
    COUNT(CASE WHEN treatment_applied THEN 1 END) as treated_count
FROM pest_detections
WHERE user_id = ?
GROUP BY pest_name, pest_type
ORDER BY detection_count DESC;

-- Get recent untreated pest detections
SELECT * FROM pest_detections
WHERE user_id = ? AND treatment_applied = FALSE
ORDER BY detection_date DESC
LIMIT 10;

-- ============================================================================
-- MARKET PRICE QUERIES
-- ============================================================================

-- Get latest prices for all commodities
SELECT DISTINCT ON (commodity, state)
    *
FROM market_prices
ORDER BY commodity, state, price_date DESC;

-- Get price trends for a commodity
SELECT 
    price_date,
    state,
    AVG(price) as avg_price,
    MIN(price) as min_price,
    MAX(price) as max_price
FROM market_prices
WHERE commodity = ?
AND price_date >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY price_date, state
ORDER BY price_date DESC;

-- Get best prices by state
SELECT 
    state,
    commodity,
    MAX(price) as best_price,
    price_date
FROM market_prices
WHERE price_date >= CURRENT_DATE - INTERVAL '7 days'
GROUP BY state, commodity, price_date
ORDER BY state, best_price DESC;

-- ============================================================================
-- FARM ANALYTICS QUERIES
-- ============================================================================

-- Get financial summary
SELECT 
    SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) as total_income,
    SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) as total_expenses,
    SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE -amount END) as net_profit
FROM farm_transactions
WHERE user_id = ?;

-- Get transactions by category
SELECT 
    category,
    transaction_type,
    COUNT(*) as transaction_count,
    SUM(amount) as total_amount
FROM farm_transactions
WHERE user_id = ?
GROUP BY category, transaction_type
ORDER BY total_amount DESC;

-- Get monthly financial report
SELECT 
    DATE_TRUNC('month', transaction_date) as month,
    SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) as income,
    SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) as expenses,
    SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE -amount END) as profit
FROM farm_transactions
WHERE user_id = ?
GROUP BY DATE_TRUNC('month', transaction_date)
ORDER BY month DESC;

-- ============================================================================
-- WEATHER QUERIES
-- ============================================================================

-- Get latest weather for location
SELECT * FROM weather_data
WHERE location = ?
ORDER BY date DESC
LIMIT 1;

-- Get 7-day forecast
SELECT * FROM weather_data
WHERE location = ?
AND date >= CURRENT_DATE
ORDER BY date ASC
LIMIT 7;

-- Get weather history
SELECT 
    DATE_TRUNC('month', date) as month,
    AVG(temperature) as avg_temp,
    AVG(humidity) as avg_humidity,
    SUM(rainfall) as total_rainfall
FROM weather_data
WHERE location = ?
GROUP BY DATE_TRUNC('month', date)
ORDER BY month DESC;

-- ============================================================================
-- SOIL ANALYSIS QUERIES
-- ============================================================================

-- Get latest soil analysis
SELECT * FROM soil_analysis
WHERE user_id = ?
ORDER BY analysis_date DESC
LIMIT 1;

-- Get soil analysis history
SELECT * FROM soil_analysis
WHERE user_id = ?
ORDER BY analysis_date DESC;

-- Get soil health trends
SELECT 
    analysis_date,
    ph_level,
    nitrogen,
    phosphorus,
    potassium,
    organic_matter
FROM soil_analysis
WHERE user_id = ?
ORDER BY analysis_date ASC;

-- ============================================================================
-- GOVERNMENT SCHEMES QUERIES
-- ============================================================================

-- Get active schemes
SELECT * FROM government_schemes
WHERE is_active = TRUE
AND (end_date IS NULL OR end_date >= CURRENT_DATE)
ORDER BY created_at DESC;

-- Get schemes by type
SELECT * FROM government_schemes
WHERE scheme_type = ?
AND is_active = TRUE
ORDER BY scheme_name;

-- Get user's scheme applications
SELECT 
    sa.*,
    gs.scheme_name,
    gs.scheme_type
FROM scheme_applications sa
JOIN government_schemes gs ON sa.scheme_id = gs.scheme_id
WHERE sa.user_id = ?
ORDER BY sa.application_date DESC;

-- Get application statistics
SELECT 
    status,
    COUNT(*) as count
FROM scheme_applications
WHERE user_id = ?
GROUP BY status;

-- ============================================================================
-- DASHBOARD QUERIES
-- ============================================================================

-- Get complete dashboard data
SELECT 
    (SELECT COUNT(*) FROM crops WHERE user_id = ? AND status = 'active') as active_crops,
    (SELECT SUM(farm_area) FROM crops WHERE user_id = ?) as total_farm_area,
    (SELECT COUNT(*) FROM irrigation_records WHERE user_id = ?) as total_irrigations,
    (SELECT SUM(water_used) FROM irrigation_records WHERE user_id = ?) as total_water_used,
    (SELECT COUNT(*) FROM pest_detections WHERE user_id = ?) as total_pest_detections,
    (SELECT SUM(CASE WHEN transaction_type = 'income' THEN amount ELSE 0 END) 
     FROM farm_transactions WHERE user_id = ?) as total_income,
    (SELECT SUM(CASE WHEN transaction_type = 'expense' THEN amount ELSE 0 END) 
     FROM farm_transactions WHERE user_id = ?) as total_expenses;

-- Get recent activities
(SELECT 'crop' as type, crop_name as name, created_at as date FROM crops WHERE user_id = ? ORDER BY created_at DESC LIMIT 5)
UNION ALL
(SELECT 'irrigation' as type, CAST(water_used AS VARCHAR) || ' L' as name, created_at as date FROM irrigation_records WHERE user_id = ? ORDER BY created_at DESC LIMIT 5)
UNION ALL
(SELECT 'pest' as type, pest_name as name, detection_date as date FROM pest_detections WHERE user_id = ? ORDER BY detection_date DESC LIMIT 5)
ORDER BY date DESC
LIMIT 10;
