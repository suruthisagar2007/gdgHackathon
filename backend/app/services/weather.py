"""Weather service for fetching and managing forecast data."""
import logging
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import requests
from sqlalchemy.orm import Session
from app.models.models import WeatherData
from app.core.config import settings
from functools import lru_cache

logger = logging.getLogger(__name__)


class WeatherService:
    """Fetch and store weather data from third-party APIs."""
    
    def __init__(self):
        self.api_key = settings.WEATHER_API_KEY
        self.api_url = settings.WEATHER_API_URL
        self.timeout = 10
    
    def fetch_current_weather(self, latitude: float, longitude: float) -> Optional[Dict]:
        """
        Fetch current weather for location.
        Uses OpenWeatherMap API, with Open-Meteo fallback.
        """
        try:
            # Primary source: OpenWeatherMap (if API key available)
            if self.api_key:
                url = f"{self.api_url}/weather"
                params = {
                    'lat': latitude,
                    'lon': longitude,
                    'appid': self.api_key,
                    'units': 'metric'
                }

                response = requests.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()

                data = response.json()
                return {
                    'latitude': latitude,
                    'longitude': longitude,
                    'rainfall_mm': data.get('rain', {}).get('1h', 0),
                    'humidity_percent': data.get('main', {}).get('humidity'),
                    'temperature_celsius': data.get('main', {}).get('temp'),
                    'wind_speed_kmph': data.get('wind', {}).get('speed', 0) * 3.6,  # m/s to km/h
                    'pressure_hpa': data.get('main', {}).get('pressure'),
                    'weather_alert': data.get('weather', [{}])[0].get('main'),
                    'observation_time': datetime.utcnow(),
                    'data_source': 'openweathermap',
                    'is_forecast': False
                }
        except requests.exceptions.RequestException as e:
            logger.warning(f"OpenWeatherMap fetch failed, trying fallback provider: {e}")

        # Fallback source: Open-Meteo (no API key)
        try:
            fallback_url = "https://api.open-meteo.com/v1/forecast"
            fallback_params = {
                "latitude": latitude,
                "longitude": longitude,
                "current": "temperature_2m,relative_humidity_2m,rain,wind_speed_10m,pressure_msl",
            }
            response = requests.get(fallback_url, params=fallback_params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            current = data.get("current", {})
            return {
                'latitude': latitude,
                'longitude': longitude,
                'rainfall_mm': current.get('rain', 0),
                'humidity_percent': current.get('relative_humidity_2m'),
                'temperature_celsius': current.get('temperature_2m'),
                'wind_speed_kmph': current.get('wind_speed_10m'),
                'pressure_hpa': current.get('pressure_msl'),
                'weather_alert': None,
                'observation_time': datetime.utcnow(),
                'data_source': 'open-meteo',
                'is_forecast': False
            }
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching weather from fallback provider: {e}")
            return None
    
    def fetch_forecast(self, latitude: float, longitude: float, hours_ahead: int = 24) -> Optional[List[Dict]]:
        """
        Fetch weather forecast.
        Returns list of hourly forecasts.
        """
        try:
            url = f"{self.api_url}/forecast"
            params = {
                'lat': latitude,
                'lon': longitude,
                'appid': self.api_key,
                'units': 'metric',
                'cnt': min(hours_ahead, 40)  # API limit
            }
            
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            forecasts = []
            
            for item in data.get('list', []):
                forecast = {
                    'latitude': latitude,
                    'longitude': longitude,
                    'observation_time': datetime.fromtimestamp(item['dt']),
                    'rainfall_mm': item.get('rain', {}).get('1h', 0),
                    'rainfall_cumulative_24h_mm': item.get('rain', {}).get('3h', 0) * 8,  # Approximate
                    'humidity_percent': item.get('main', {}).get('humidity'),
                    'temperature_celsius': item.get('main', {}).get('temp'),
                    'wind_speed_kmph': item.get('wind', {}).get('speed', 0) * 3.6,
                    'weather_alert': item.get('weather', [{}])[0].get('main'),
                    'data_source': 'openweathermap',
                    'is_forecast': True
                }
                forecasts.append(forecast)
            
            return forecasts
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching forecast: {e}")
            return None
    
    def store_weather_data(self, db: Session, weather_data: Dict) -> Optional[str]:
        """Store weather data in database."""
        try:
            import uuid
            weather = WeatherData(
                id=str(uuid.uuid4()),
                **weather_data
            )
            db.add(weather)
            db.commit()
            return weather.id
        except Exception as e:
            logger.error(f"Error storing weather data: {e}")
            db.rollback()
            return None
    
    def get_recent_weather(self, db: Session, latitude: float, longitude: float, hours: int = 24) -> List[Dict]:
        """Get recent weather observations."""
        cutoff = datetime.utcnow() - timedelta(hours=hours)
        
        weather_records = db.query(WeatherData).filter(
            WeatherData.latitude >= latitude - 0.01,
            WeatherData.latitude <= latitude + 0.01,
            WeatherData.longitude >= longitude - 0.01,
            WeatherData.longitude <= longitude + 0.01,
            WeatherData.observation_time >= cutoff,
            WeatherData.is_forecast == False
        ).order_by(WeatherData.observation_time.desc()).all()
        
        return [
            {
                'observation_time': w.observation_time,
                'rainfall_mm': w.rainfall_mm,
                'humidity_percent': w.humidity_percent,
                'temperature_celsius': w.temperature_celsius,
                'weather_alert': w.weather_alert
            }
            for w in weather_records
        ]
    
    def check_weather_alerts(self, db: Session) -> List[Dict]:
        """Check for active weather alerts."""
        recent_weather = db.query(WeatherData).filter(
            WeatherData.weather_alert.isnot(None),
            WeatherData.observation_time >= datetime.utcnow() - timedelta(hours=6)
        ).all()
        
        alerts = []
        for w in recent_weather:
            if w.weather_alert:
                alerts.append({
                    'location': (w.latitude, w.longitude),
                    'alert_type': w.weather_alert,
                    'timestamp': w.observation_time
                })
        
        return alerts
