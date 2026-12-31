"""
Helper functions for crop recommendation
"""
import requests

WMO_CODE_MAP = {
    0: 'Clear',
    1: 'Clear',
    2: 'Partly Cloudy',
    3: 'Cloudy',
    45: 'Cloudy',
    48: 'Cloudy',
    51: 'Rainy',
    53: 'Rainy',
    55: 'Rainy',
    61: 'Rainy',
    63: 'Rainy',
    65: 'Rainy',
    80: 'Rainy',
    81: 'Rainy',
    82: 'Rainy',
    95: 'Rainy',
}


def get_weather_data(location, coordinates=None):
    """Get real-time weather data for location via Open-Meteo (no API key required)."""
    lat = None
    lon = None
    resolved_location = location or 'India'

    if isinstance(coordinates, dict):
        lat = coordinates.get('lat') or coordinates.get('latitude')
        lon = coordinates.get('lon') or coordinates.get('longitude')

    try:
        if (lat is None or lon is None) and location:
            geo_res = requests.get(
                'https://geocoding-api.open-meteo.com/v1/search',
                params={'name': location, 'count': 1, 'language': 'en', 'format': 'json'},
                timeout=8,
            )
            if geo_res.status_code == 200:
                results = geo_res.json().get('results') or []
                if results:
                    lat = results[0].get('latitude')
                    lon = results[0].get('longitude')
                    resolved_location = results[0].get('name') or resolved_location

        if lat is not None and lon is not None:
            weather_res = requests.get(
                'https://api.open-meteo.com/v1/forecast',
                params={
                    'latitude': lat,
                    'longitude': lon,
                    'current': 'temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m',
                    'timezone': 'auto',
                },
                timeout=8,
            )
            if weather_res.status_code == 200:
                current = weather_res.json().get('current') or {}
                code = int(current.get('weather_code', 0) or 0)
                return {
                    'location': resolved_location,
                    'temperature': round(float(current.get('temperature_2m', 28))),
                    'humidity': round(float(current.get('relative_humidity_2m', 65))),
                    'rainfall': round(float(current.get('precipitation', 0)), 1),
                    'wind_speed': round(float(current.get('wind_speed_10m', 0)), 1),
                    'condition': WMO_CODE_MAP.get(code, 'Clear'),
                    'is_real_time': True,
                    'source': 'Open-Meteo',
                }
    except Exception as e:
        print(f"Real-time weather lookup failed: {e}")

    return {
        'location': resolved_location,
        'temperature': 28,
        'humidity': 65,
        'rainfall': 0,
        'condition': 'Clear',
        'is_real_time': False,
        'source': 'Fallback',
    }


def get_crop_recommendations(soil_type, soil_ph, season, water_availability, budget, weather, farm_size, live_prices=None):
    """Generate crop recommendations based on conditions and optional live market prices."""
    live_prices = live_prices or {}
    
    # Comprehensive crop database
    crops_database = {
        'rice': {
            'name': 'Rice',
            'icon': '🌾',
            'description': 'Staple food crop, high demand',
            'soil_types': ['clay', 'loamy', 'alluvial'],
            'seasons': ['kharif'],
            'water_need': 'high',
            'ph_range': (5.5, 7.0),
            'growing_period': '120-150 days',
            'yield': '40-50 quintals/acre',
            'market_price': 2000,
            'investment': 25000,
            'profit_margin': 35
        },
        'wheat': {
            'name': 'Wheat',
            'icon': '🌾',
            'description': 'Major cereal crop, excellent market',
            'soil_types': ['loamy', 'clay', 'alluvial'],
            'seasons': ['rabi'],
            'water_need': 'medium',
            'ph_range': (6.0, 7.5),
            'growing_period': '120-140 days',
            'yield': '25-30 quintals/acre',
            'market_price': 2150,
            'investment': 20000,
            'profit_margin': 40
        },
        'cotton': {
            'name': 'Cotton',
            'icon': '☁️',
            'description': 'Cash crop, high profit potential',
            'soil_types': ['black', 'alluvial', 'red'],
            'seasons': ['kharif'],
            'water_need': 'medium',
            'ph_range': (6.0, 8.0),
            'growing_period': '150-180 days',
            'yield': '15-20 quintals/acre',
            'market_price': 6500,
            'investment': 35000,
            'profit_margin': 50
        },
        'maize': {
            'name': 'Maize',
            'icon': '🌽',
            'description': 'Versatile crop, good market',
            'soil_types': ['loamy', 'sandy', 'alluvial'],
            'seasons': ['kharif', 'rabi'],
            'water_need': 'medium',
            'ph_range': (5.5, 7.5),
            'growing_period': '90-120 days',
            'yield': '20-25 quintals/acre',
            'market_price': 1850,
            'investment': 18000,
            'profit_margin': 38
        },
        'tomato': {
            'name': 'Tomato',
            'icon': '🍅',
            'description': 'tomatoDesc',
            'soil_types': ['loamy', 'sandy', 'red'],
            'seasons': ['rabi', 'zaid'],
            'water_need': 'medium',
            'ph_range': (6.0, 7.0),
            'growing_period': '90-120 days',
            'yield': '150-200 quintals/acre',
            'market_price': 2500,
            'investment': 30000,
            'profit_margin': 55
        },
        'potato': {
            'name': 'Potato',
            'icon': '🥔',
            'description': 'potatoDesc',
            'soil_types': ['loamy', 'sandy', 'alluvial'],
            'seasons': ['rabi'],
            'water_need': 'medium',
            'ph_range': (5.5, 6.5),
            'growing_period': '90-120 days',
            'yield': '100-150 quintals/acre',
            'market_price': 1800,
            'investment': 28000,
            'profit_margin': 42
        }
    }
    
    recommendations = []
    
    for crop_id, crop in crops_database.items():
        suitability = 0
        reasons = []
        
        # Check soil type compatibility
        if soil_type in crop['soil_types']:
            suitability += 30
            reasons.append("excellent_soil_match")
        elif soil_type:
            suitability += 10
            reasons.append("can_grow_with_amendments")
        
        # Check season compatibility
        if season in crop['seasons'] or 'perennial' in crop['seasons']:
            suitability += 25
            reasons.append("perfect_season_match")
        
        # Check water availability
        water_match = {
            'high': ['high', 'medium'],
            'medium': ['medium', 'low'],
            'low': ['low']
        }
        if crop['water_need'] in water_match.get(water_availability, []):
            suitability += 20
            reasons.append("water_requirement_match")
        
        # Check pH compatibility
        if soil_ph:
            ph_min, ph_max = crop['ph_range']
            if ph_min <= float(soil_ph) <= ph_max:
                suitability += 15
                reasons.append("ideal_ph_range")
        else:
            suitability += 10
        
        # Check budget compatibility
        budget_ranges = {
            'low': (0, 50000),
            'medium': (50000, 200000),
            'high': (200000, float('inf'))
        }
        budget_min, budget_max = budget_ranges.get(budget, (0, float('inf')))
        investment_per_farm = crop['investment'] * farm_size
        
        if budget_min <= investment_per_farm <= budget_max:
            suitability += 10
            reasons.append("fits_budget")
        
        # Weather bonus
        if weather['temperature'] >= 25 and crop_id in ['cotton', 'tomato']:
            suitability += 5
            reasons.append("favorable_temperature")
        
        if suitability >= 50:
            live_price = live_prices.get(crop['name'].lower())
            recommendations.append({
                'name': crop['name'],
                'icon': crop['icon'],
                'description': crop['description'],
                'suitability': min(suitability, 100),
                'growing_period': crop['growing_period'],
                'yield': crop['yield'],
                'market_price': live_price if live_price is not None else crop['market_price'],
                'price_is_real_time': live_price is not None,
                'investment': crop['investment'] * farm_size,
                'profit_margin': crop['profit_margin'],
                'reasons': reasons[:4]
            })
    
    recommendations.sort(key=lambda x: x['suitability'], reverse=True)
    return recommendations[:6]
    
def get_farming_tips(soil_type, season, weather):
    """Generate farming tips based on conditions"""
    tips = []
    
    soil_tips = {
        'clay': {
            'icon': '🌍',
            'title': 'clay_soil_mgmt_title',
            'description': 'clay_soil_mgmt_desc'
        },
        'sandy': {
            'icon': '🏖️',
            'title': 'sandy_soil_care_title',
            'description': 'sandy_soil_care_desc'
        },
        'loamy': {
            'icon': '✨',
            'title': 'loamy_soil_adv_title',
            'description': 'loamy_soil_adv_desc'
        }
    }
    
    if soil_type in soil_tips:
        tips.append(soil_tips[soil_type])
    
    season_tips = {
        'kharif': {
            'icon': '🌧️',
            'title': 'monsoon_season_tips_title',
            'description': 'monsoon_season_tips_desc'
        },
        'rabi': {
            'icon': '❄️',
            'title': 'winter_season_tips_title',
            'description': 'winter_season_tips_desc'
        }
    }
    
    if season in season_tips:
        tips.append(season_tips[season])
    
    return tips[:5]
