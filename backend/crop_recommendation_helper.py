"""
Helper functions for crop recommendation
"""
import random

def get_weather_data(location):
    """Get weather data for location (simulated)"""
    conditions = ['Clear', 'Sunny', 'Partly Cloudy', 'Cloudy', 'Rainy']
    
    return {
        'location': location,
        'temperature': random.randint(20, 35),
        'humidity': random.randint(40, 80),
        'rainfall': random.randint(0, 100),
        'condition': random.choice(conditions)
    }

def get_crop_recommendations(soil_type, soil_ph, season, water_availability, budget, weather, farm_size):
    """Generate crop recommendations based on conditions"""
    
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
            recommendations.append({
                'name': crop['name'],
                'icon': crop['icon'],
                'description': crop['description'],
                'suitability': min(suitability, 100),
                'growing_period': crop['growing_period'],
                'yield': crop['yield'],
                'market_price': crop['market_price'],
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
