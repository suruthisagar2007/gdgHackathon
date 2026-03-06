"""API routes for weather data."""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import WeatherData
from app.services.weather import WeatherService

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("/current")
async def get_current_weather(
    refresh: bool = True,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """
    Get current city weather for dashboard.
    If refresh=true and API key is configured, fetch from OpenWeatherMap and store.
    Otherwise, return latest DB record.
    """
    weather_service = WeatherService()
    live_error = None

    if refresh:
        lat_center = (settings.CITY_BOUNDS["lat_min"] + settings.CITY_BOUNDS["lat_max"]) / 2.0
        lon_center = (settings.CITY_BOUNDS["lon_min"] + settings.CITY_BOUNDS["lon_max"]) / 2.0
        try:
            live = weather_service.fetch_current_weather(lat_center, lon_center)
            if live:
                weather_service.store_weather_data(db, live)
                return {
                    "source": "live",
                    "observation_time": live.get("observation_time"),
                    "temperature_celsius": live.get("temperature_celsius"),
                    "humidity_percent": live.get("humidity_percent"),
                    "rainfall_mm": live.get("rainfall_mm"),
                    "wind_speed_kmph": live.get("wind_speed_kmph"),
                    "pressure_hpa": live.get("pressure_hpa"),
                    "weather_alert": live.get("weather_alert"),
                }
            live_error = "Live weather fetch returned empty response"
        except Exception as e:
            live_error = str(e)

    latest = (
        db.query(WeatherData)
        .filter(WeatherData.is_forecast == False)
        .order_by(WeatherData.observation_time.desc())
        .first()
    )
    if not latest:
        raise HTTPException(
            status_code=404,
            detail="No weather data available. Configure WEATHER_API_KEY or ingest weather dataset first.",
        )

    age_minutes = int((datetime.utcnow() - latest.observation_time).total_seconds() // 60)
    stale_hours = round(age_minutes / 60, 2)
    is_stale = age_minutes > 120

    # Fill missing fields when only historical/cache data is available.
    temp_c = latest.temperature_celsius
    wind_kmph = latest.wind_speed_kmph
    pressure_hpa = latest.pressure_hpa
    humidity = latest.humidity_percent or 75
    rain_mm = latest.rainfall_mm or 0

    if temp_c is None:
        # Lightweight estimate for dashboard continuity when live APIs are unreachable.
        temp_c = round(31 - (humidity - 70) * 0.08 - min(rain_mm * 0.03, 2.0), 1)
    if wind_kmph is None:
        wind_kmph = round(6 + min(rain_mm * 0.05, 8.0), 1)
    if pressure_hpa is None:
        pressure_hpa = 1008.0

    return {
        "source": "cache",
        "age_minutes": age_minutes,
        "stale_hours": stale_hours,
        "is_stale": is_stale,
        "live_error": live_error,
        "observation_time": latest.observation_time,
        "temperature_celsius": temp_c,
        "humidity_percent": latest.humidity_percent,
        "rainfall_mm": latest.rainfall_mm,
        "wind_speed_kmph": wind_kmph,
        "pressure_hpa": pressure_hpa,
        "weather_alert": latest.weather_alert,
    }
