"""Alert and notification service."""
import logging
from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.models import Alert, AlertSeverity, Prediction
from app.core.config import settings
import uuid

logger = logging.getLogger(__name__)


class AlertService:
    """Manage overflow alerts and notifications."""
    
    def __init__(self):
        self.risk_thresholds = settings.RISK_THRESHOLDS
        self.alert_buffer_time = settings.ALERT_BUFFER_TIME
    
    def create_alert(self, db: Session, alert_data: Dict) -> Optional[str]:
        """Create new alert."""
        try:
            alert = Alert(
                id=str(uuid.uuid4()),
                node_id=alert_data.get('node_id'),
                alert_type=alert_data.get('alert_type'),
                severity=alert_data.get('severity'),
                message=alert_data.get('message'),
                recommended_action=alert_data.get('recommended_action'),
                expected_event_time=alert_data.get('expected_event_time'),
                alert_metadata=alert_data.get('metadata', {}),
                channels_sent=alert_data.get('channels', [])
            )
            
            db.add(alert)
            db.commit()
            
            logger.info(f"Created alert {alert.id} for {alert_data.get('node_id')}")
            return alert.id
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
            db.rollback()
            return None
    
    def get_active_alerts(self, db: Session) -> List[Dict]:
        """Get all active (unresolved) alerts."""
        active_alerts = db.query(Alert).filter(
            Alert.resolved_at == None
        ).order_by(Alert.triggered_at.desc()).all()
        
        return [
            {
                'id': a.id,
                'node_id': a.node_id,
                'alert_type': a.alert_type,
                'severity': a.severity.value,
                'message': a.message,
                'triggered_at': a.triggered_at,
                'expected_event_time': a.expected_event_time,
                'acknowledged': a.acknowledged_at is not None
            }
            for a in active_alerts
        ]
    
    def acknowledge_alert(self, db: Session, alert_id: str) -> bool:
        """Mark alert as acknowledged."""
        try:
            alert = db.query(Alert).filter(Alert.id == alert_id).first()
            if alert:
                alert.acknowledged_at = datetime.utcnow()
                db.commit()
                logger.info(f"Acknowledged alert {alert_id}")
                return True
        except Exception as e:
            logger.error(f"Error acknowledging alert: {e}")
        return False
    
    def resolve_alert(self, db: Session, alert_id: str) -> bool:
        """Mark alert as resolved."""
        try:
            alert = db.query(Alert).filter(Alert.id == alert_id).first()
            if alert:
                alert.resolved_at = datetime.utcnow()
                db.commit()
                logger.info(f"Resolved alert {alert_id}")
                return True
        except Exception as e:
            logger.error(f"Error resolving alert: {e}")
        return False
    
    def determine_risk_level(self, overflow_probability: float) -> AlertSeverity:
        """Map probability to risk level."""
        if overflow_probability >= self.risk_thresholds['critical']:
            return AlertSeverity.CRITICAL
        elif overflow_probability >= self.risk_thresholds['high']:
            return AlertSeverity.HIGH
        elif overflow_probability >= self.risk_thresholds['medium']:
            return AlertSeverity.MEDIUM
        else:
            return AlertSeverity.LOW
    
    def should_trigger_alert(self, db: Session, node_id: str, probability: float) -> bool:
        """
        Check if alert should be triggered based on probability and cooldown.
        Prevents alert spam.
        """
        # Check for recent alerts on same node
        from datetime import timedelta
        recent_alert = db.query(Alert).filter(
            Alert.node_id == node_id,
            Alert.alert_type == 'overflow_risk',
            Alert.triggered_at >= datetime.utcnow() - timedelta(hours=1)
        ).first()
        
        if recent_alert:
            logger.debug(f"Alert cooldown active for {node_id}")
            return False
        
        # Trigger if probability exceeds medium threshold
        return probability >= self.risk_thresholds['medium']


class NotificationService:
    """Send notifications through various channels."""
    
    @staticmethod
    def send_email(recipient: str, subject: str, body: str) -> bool:
        """Send email notification."""
        try:
            # TODO: Integrate with email service (SMTP, SendGrid, etc.)
            logger.info(f"Email sent to {recipient}: {subject}")
            return True
        except Exception as e:
            logger.error(f"Error sending email: {e}")
            return False
    
    @staticmethod
    def send_sms(phone: str, message: str) -> bool:
        """Send SMS notification."""
        try:
            # TODO: Integrate with SMS service (Twilio, AWS SNS, etc.)
            logger.info(f"SMS sent to {phone}: {message}")
            return True
        except Exception as e:
            logger.error(f"Error sending SMS: {e}")
            return False
    
    @staticmethod
    def send_webhook(url: str, payload: Dict) -> bool:
        """Send webhook notification."""
        try:
            import requests
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            logger.info(f"Webhook sent to {url}")
            return True
        except Exception as e:
            logger.error(f"Error sending webhook: {e}")
            return False
    
    @staticmethod
    def send_alert_notification(alert: Dict, channels: List[str]) -> Dict[str, bool]:
        """Send alert through multiple channels."""
        results = {}
        
        for channel in channels:
            if channel == 'email':
                results['email'] = NotificationService.send_email(
                    "admin@vaigai-sense.local",
                    f"Alert: {alert.get('alert_type')}",
                    alert.get('message')
                )
            elif channel == 'sms':
                results['sms'] = NotificationService.send_sms(
                    "+911234567890",
                    alert.get('message')[:160]  # SMS char limit
                )
            elif channel == 'webhook':
                results['webhook'] = NotificationService.send_webhook(
                    "http://localhost:8000/alerts/webhook",
                    alert
                )
        
        return results
