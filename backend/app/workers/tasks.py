"""Celery worker tasks for async processing."""
import logging
from celery import Celery
from datetime import datetime
from app.core.config import settings
from sqlalchemy.orm import SessionLocal

logger = logging.getLogger(__name__)

# Initialize Celery app
app = Celery(
    'vaigai_sense',
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
)


@app.task(bind=True, max_retries=3)
def fetch_weather_data(self, latitude: float, longitude: float):
    """Fetch weather data from API."""
    try:
        from app.services.weather import WeatherService
        from app.core.database import SessionLocal
        
        db = SessionLocal()
        weather_service = WeatherService()
        
        # Fetch current weather
        current = weather_service.fetch_current_weather(latitude, longitude)
        if current:
            weather_service.store_weather_data(db, current)
        
        # Fetch forecast
        forecast = weather_service.fetch_forecast(latitude, longitude)
        if forecast:
            for f in forecast:
                weather_service.store_weather_data(db, f)
        
        db.close()
        logger.info(f"Weather data fetched for ({latitude}, {longitude})")
        return {'status': 'success'}
    
    except Exception as exc:
        logger.error(f"Error fetching weather: {exc}")
        raise self.retry(exc=exc, countdown=60)


@app.task(bind=True, max_retries=3)
def run_prediction_forecast(self):
    """Run citywide 24-hour forecast."""
    try:
        from app.services.prediction import PredictionService
        from app.core.database import SessionLocal
        
        db = SessionLocal()
        prediction_service = PredictionService(db)
        
        result = prediction_service.run_citywide_forecast()
        
        db.close()
        logger.info(f"Forecast complete: {result}")
        return result
    
    except Exception as exc:
        logger.error(f"Error running forecast: {exc}")
        raise self.retry(exc=exc, countdown=60)


@app.task(bind=True, max_retries=3)
def trigger_alerts(self, node_id: str, probability: float):
    """Trigger alert if conditions met."""
    try:
        from app.services.alerting import AlertService, NotificationService
        from app.core.database import SessionLocal
        
        db = SessionLocal()
        alert_service = AlertService()
        
        if alert_service.should_trigger_alert(db, node_id, probability):
            severity = alert_service.determine_risk_level(probability)
            
            alert_data = {
                'node_id': node_id,
                'alert_type': 'overflow_risk',
                'severity': severity,
                'message': f"High overflow risk at node {node_id}",
                'recommended_action': 'Dispatch sanitation team for desilting',
                'expected_event_time': datetime.utcnow(),
                'channels': settings.ALERT_CHANNELS
            }
            
            alert_id = alert_service.create_alert(db, alert_data)
            
            if alert_id:
                NotificationService.send_alert_notification(alert_data, settings.ALERT_CHANNELS)
        
        db.close()
        return {'status': 'success', 'alert_triggered': True}
    
    except Exception as exc:
        logger.error(f"Error triggering alert: {exc}")
        raise self.retry(exc=exc, countdown=30)


@app.task(bind=True)
def cleanup_old_data(self):
    """Cleanup old predictions and weather data."""
    try:
        from app.core.database import SessionLocal
        from app.models.models import Prediction, WeatherData
        from datetime import timedelta
        
        db = SessionLocal()
        
        # Delete predictions older than 30 days
        cutoff = datetime.utcnow() - timedelta(days=30)
        db.query(Prediction).filter(Prediction.created_at < cutoff).delete()
        
        # Delete weather data older than 7 days
        cutoff = datetime.utcnow() - timedelta(days=7)
        db.query(WeatherData).filter(WeatherData.created_at < cutoff).delete()
        
        db.commit()
        db.close()
        
        logger.info("Cleanup task completed")
        return {'status': 'success'}
    
    except Exception as e:
        logger.error(f"Error in cleanup: {e}")
        return {'status': 'error', 'message': str(e)}


# Periodic task schedule
from celery.schedules import crontab

app.conf.beat_schedule = {
    'fetch-weather-every-hour': {
        'task': 'app.workers.tasks.fetch_weather_data',
        'schedule': crontab(minute=0),
        'args': (9.95, 77.75),  # Madurai coordinates
    },
    'run-forecast-hourly': {
        'task': 'app.workers.tasks.run_prediction_forecast',
        'schedule': crontab(minute=0),
    },
    'cleanup-daily': {
        'task': 'app.workers.tasks.cleanup_old_data',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
    }
}
