"""
Helper functions for crop recommendation using:
  - Real-time weather from Open-Meteo (no API key required)
  - Trained RandomForestClassifier exported to backend/ml/crop_model.json
    (1,400 samples, 13 crops, zero heavy ML runtime dependencies on Vercel)
"""
import json
import os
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

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ml', 'crop_model.json')
_MODEL_CACHE = None

SEASON_MAP = {
    'kharif': 'rainy',
    'monsoon': 'rainy',
    'rainy': 'rainy',
    'rabi': 'winter',
    'winter': 'winter',
    'zaid': 'summer',
    'summer': 'summer',
    'spring': 'spring',
}

WATER_AVAILABILITY_MM = {
    'low': 55.0,
    'medium': 110.0,
    'high': 220.0,
}

# Metadata for all 13 crops predicted by the trained RandomForest model
CROPS_METADATA = {
    'rice': {
        'name': 'Rice',
        'icon': '🌾',
        'description': 'Staple kharif cereal crop with high water requirement',
        'soil_types': ['clay', 'loamy', 'alluvial'],
        'growing_period': '120-150 days',
        'yield': '40-50 quintals/acre',
        'market_price': 2200,
        'investment': 25000,
        'profit_margin': 35,
    },
    'maize': {
        'name': 'Maize',
        'icon': '🌽',
        'description': 'Versatile cereal crop suitable for rainy and winter seasons',
        'soil_types': ['loamy', 'sandy', 'alluvial'],
        'growing_period': '90-120 days',
        'yield': '20-25 quintals/acre',
        'market_price': 2090,
        'investment': 18000,
        'profit_margin': 38,
    },
    'chickpea': {
        'name': 'Chickpea',
        'icon': '🫘',
        'description': 'High-protein rabi pulse crop with low water need',
        'soil_types': ['loamy', 'clay', 'black'],
        'growing_period': '95-115 days',
        'yield': '8-12 quintals/acre',
        'market_price': 5440,
        'investment': 14000,
        'profit_margin': 45,
    },
    'kidneybeans': {
        'name': 'Kidney Beans',
        'icon': '🫘',
        'description': 'Nutritious rajma pulse suited to cool, moderate climates',
        'soil_types': ['loamy', 'alluvial', 'red'],
        'growing_period': '100-120 days',
        'yield': '6-10 quintals/acre',
        'market_price': 8500,
        'investment': 16000,
        'profit_margin': 48,
    },
    'pigeonpeas': {
        'name': 'Pigeon Peas',
        'icon': '🌿',
        'description': 'Drought-tolerant tur/arhar pulse with strong market demand',
        'soil_types': ['black', 'loamy', 'red'],
        'growing_period': '150-180 days',
        'yield': '6-9 quintals/acre',
        'market_price': 7550,
        'investment': 15000,
        'profit_margin': 46,
    },
    'mothbeans': {
        'name': 'Moth Beans',
        'icon': '🌱',
        'description': 'Heat- and drought-resilient dryland pulse crop',
        'soil_types': ['sandy', 'loamy', 'red'],
        'growing_period': '75-90 days',
        'yield': '4-6 quintals/acre',
        'market_price': 6800,
        'investment': 10000,
        'profit_margin': 40,
    },
    'mungbean': {
        'name': 'Mung Bean',
        'icon': '🫛',
        'description': 'Short-duration moong pulse ideal for warm conditions',
        'soil_types': ['loamy', 'sandy', 'alluvial'],
        'growing_period': '60-75 days',
        'yield': '4-7 quintals/acre',
        'market_price': 8558,
        'investment': 12000,
        'profit_margin': 44,
    },
    'blackgram': {
        'name': 'Black Gram',
        'icon': '🫘',
        'description': 'Urad dal pulse crop with reliable domestic demand',
        'soil_types': ['loamy', 'black', 'clay'],
        'growing_period': '70-90 days',
        'yield': '5-8 quintals/acre',
        'market_price': 7400,
        'investment': 13000,
        'profit_margin': 43,
    },
    'lentil': {
        'name': 'Lentil',
        'icon': '🥣',
        'description': 'Cool-season masoor dal pulse requiring modest irrigation',
        'soil_types': ['loamy', 'clay', 'alluvial'],
        'growing_period': '100-120 days',
        'yield': '5-8 quintals/acre',
        'market_price': 6425,
        'investment': 12500,
        'profit_margin': 42,
    },
    'watermelon': {
        'name': 'Watermelon',
        'icon': '🍉',
        'description': 'High-value summer fruit crop thriving in warm, sunny weather',
        'soil_types': ['sandy', 'loamy', 'alluvial'],
        'growing_period': '80-100 days',
        'yield': '120-180 quintals/acre',
        'market_price': 1500,
        'investment': 22000,
        'profit_margin': 52,
    },
    'muskmelon': {
        'name': 'Muskmelon',
        'icon': '🍈',
        'description': 'Fast-growing summer melon crop suited to dry, warm climates',
        'soil_types': ['sandy', 'loamy', 'alluvial'],
        'growing_period': '75-95 days',
        'yield': '80-120 quintals/acre',
        'market_price': 2200,
        'investment': 20000,
        'profit_margin': 50,
    },
    'cotton': {
        'name': 'Cotton',
        'icon': '☁️',
        'description': 'Major cash crop with strong fiber demand and returns',
        'soil_types': ['black', 'alluvial', 'red'],
        'growing_period': '150-180 days',
        'yield': '12-18 quintals/acre',
        'market_price': 7121,
        'investment': 32000,
        'profit_margin': 48,
    },
    'jute': {
        'name': 'Jute',
        'icon': '🧵',
        'description': 'Natural fiber crop suited to humid, high-rainfall regions',
        'soil_types': ['alluvial', 'loamy', 'clay'],
        'growing_period': '120-150 days',
        'yield': '15-22 quintals/acre',
        'market_price': 5335,
        'investment': 20000,
        'profit_margin': 38,
    },
}


def _load_crop_model():
    """Load the exported RandomForest JSON model once into memory."""
    global _MODEL_CACHE
    if _MODEL_CACHE is None:
        with open(MODEL_PATH, 'r', encoding='utf-8') as f:
            _MODEL_CACHE = json.load(f)
    return _MODEL_CACHE


def get_model_info():
    """Return metadata about the active ML model."""
    model = _load_crop_model()
    return {
        'model_type': model['model_type'],
        'dataset': model['dataset'],
        'crops_count': len(model['classes']),
        'n_estimators': model['n_estimators'],
        'test_accuracy': model['test_accuracy'],
        'cv_accuracy_5fold': model['cv_accuracy_5fold'],
        'features': model['features'],
    }


def _predict_probabilities(model_data, feature_vector):
    """Run exact RandomForest predict_proba inference in pure Python."""
    classes = model_data['classes']
    totals = [0.0] * len(classes)
    trees = model_data['trees']

    for tree in trees:
        idx = 0
        while True:
            node = tree[idx]
            if len(node) == 1:
                for cls_idx, prob in node[0]:
                    totals[cls_idx] += prob
                break
            feat, thresh, left, right = node
            idx = left if feature_vector[feat] <= thresh else right

    n_trees = float(len(trees))
    return [(classes[i], totals[i] / n_trees) for i in range(len(classes))]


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
    """Predict top crop recommendations using the trained RandomForest model + live weather & prices."""
    live_prices = live_prices or {}
    model_data = _load_crop_model()

    temperature = float(weather.get('temperature', 28))
    humidity = float(weather.get('humidity', 65))
    live_rainfall = float(weather.get('rainfall', 0) or 0)
    ph = float(soil_ph) if soil_ph not in (None, '') else 6.5

    # Map categorical water availability + live precipitation into dataset scale (20–298 mm)
    base_water = WATER_AVAILABILITY_MM.get(str(water_availability or '').strip().lower(), 110.0)
    water_mm = max(20.0, min(298.0, base_water + min(live_rainfall * 2.0, 60.0)))

    mapped_season = SEASON_MAP.get(str(season or '').strip().lower(), 'rainy')
    feature_vector = [
        temperature,
        humidity,
        ph,
        water_mm,
        1.0 if mapped_season == 'rainy' else 0.0,
        1.0 if mapped_season == 'winter' else 0.0,
        1.0 if mapped_season == 'spring' else 0.0,
        1.0 if mapped_season == 'summer' else 0.0,
    ]

    probs = _predict_probabilities(model_data, feature_vector)

    budget_ranges = {
        'low': (0, 50000),
        'medium': (50000, 200000),
        'high': (200000, float('inf')),
    }
    budget_min, budget_max = budget_ranges.get(str(budget or '').strip().lower(), (0, float('inf')))
    soil_norm = str(soil_type or '').strip().lower()

    ranked = []
    for crop_id, prob in probs:
        if prob <= 0:
            continue
        meta = CROPS_METADATA.get(crop_id)
        if not meta:
            continue

        # Light soil-type tie-breaker without overriding ML probability ordering meaningfully
        soil_match = soil_norm in meta['soil_types'] if soil_norm else False
        investment_per_farm = meta['investment'] * float(farm_size)
        fits_budget = budget_min <= investment_per_farm <= budget_max

        reasons = [f"ML prediction confidence: {round(prob * 100, 1)}%"]
        if soil_match:
            reasons.append("excellent_soil_match")
        if mapped_season:
            reasons.append("perfect_season_match")
        if fits_budget:
            reasons.append("fits_budget")

        live_price = live_prices.get(meta['name'].lower()) or live_prices.get(crop_id)
        ranked.append({
            'name': meta['name'],
            'icon': meta['icon'],
            'description': meta['description'],
            'suitability': round(prob * 100, 1),
            'ml_confidence': round(prob * 100, 2),
            'growing_period': meta['growing_period'],
            'yield': meta['yield'],
            'market_price': live_price if live_price is not None else meta['market_price'],
            'price_is_real_time': live_price is not None,
            'investment': round(investment_per_farm),
            'profit_margin': meta['profit_margin'],
            'reasons': reasons[:4],
            '_sort_key': (prob, 1 if soil_match else 0, 1 if fits_budget else 0),
        })

    ranked.sort(key=lambda x: x['_sort_key'], reverse=True)
    results = []
    for item in ranked[:6]:
        item.pop('_sort_key', None)
        results.append(item)
    return results


def get_farming_tips(soil_type, season, weather):
    """Generate farming tips based on conditions."""
    tips = []

    soil_tips = {
        'clay': {
            'icon': '🌍',
            'title': 'clay_soil_mgmt_title',
            'description': 'clay_soil_mgmt_desc',
        },
        'sandy': {
            'icon': '🏖️',
            'title': 'sandy_soil_care_title',
            'description': 'sandy_soil_care_desc',
        },
        'loamy': {
            'icon': '✨',
            'title': 'loamy_soil_adv_title',
            'description': 'loamy_soil_adv_desc',
        },
        'black': {
            'icon': '🌑',
            'title': 'loamy_soil_adv_title',
            'description': 'loamy_soil_adv_desc',
        },
    }

    if soil_type in soil_tips:
        tips.append(soil_tips[soil_type])

    season_tips = {
        'kharif': {
            'icon': '🌧️',
            'title': 'monsoon_season_tips_title',
            'description': 'monsoon_season_tips_desc',
        },
        'rabi': {
            'icon': '❄️',
            'title': 'winter_season_tips_title',
            'description': 'winter_season_tips_desc',
        },
    }

    if season in season_tips:
        tips.append(season_tips[season])

    return tips[:5]
