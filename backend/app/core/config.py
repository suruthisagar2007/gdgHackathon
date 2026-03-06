"""Configuration management for Vaigai-Sense backend."""
from typing import Optional
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings."""
    
    # API
    API_TITLE: str = "Vaigai-Sense API"
    API_VERSION: str = "2.0.0"
    API_DESCRIPTION: str = "AI Digital Twin for Madurai drainage overflow prediction"
    DEBUG: bool = False
    
    # Database - MySQL Configuration (XAMPP has no password)
    DATABASE_URL: str = "mysql+pymysql://root@localhost:3306/vaigai_sense"
    DATABASE_ECHO: bool = False
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    CACHE_TTL: int = 3600  # 1 hour
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Weather API
    WEATHER_API_KEY: str = ""
    WEATHER_API_URL: str = "https://api.openweathermap.org/data/2.5"
    WEATHER_UPDATE_INTERVAL: int = 3600  # 1 hour in seconds
    
    # Model
    MODEL_PATH: str = "./models/drainage_gnn_model.pt"
    FORECAST_HORIZON: int = 24  # hours
    FORECAST_INTERVAL: int = 3600  # 1 hour in seconds
    
    # Risk thresholds
    RISK_THRESHOLDS: dict = {
        "low": 0.3,
        "medium": 0.5,
        "high": 0.7,
        "critical": 0.85
    }
    
    # Alerting
    ALERT_CHANNELS: list = ["email", "sms", "webhook"]
    ALERT_BUFFER_TIME: int = 600  # 10 minutes before predicted overflow
    
    # Geospatial
    CITY_BOUNDS: dict = {
        "lat_min": 9.90,
        "lat_max": 9.95,
        "lon_min": 78.10,
        "lon_max": 78.15
    }
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Validation
    GEOSPATIAL_VALIDATION_ENABLED: bool = True
    DATA_QUALITY_MIN_COVERAGE: float = 0.8  # 80% data coverage required
    
    # Monitoring
    METRICS_ENABLED: bool = True
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
