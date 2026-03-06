"""API routes for alerts."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.schemas import AlertCreate, AlertResponse
from app.services.alerting import AlertService, NotificationService
from app.core.security import get_current_user
from app.models.models import Prediction, AlertSeverity
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("/", response_model=List[AlertResponse])
async def list_alerts(
    status_filter: str = "active",
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    List alerts.
    Filter by: active (unresolved) or all
    """
    alert_service = AlertService()
    
    if status_filter == "active":
        alerts = alert_service.get_active_alerts(db)
        if not alerts:
            # Backfill active alerts from latest high/critical predictions.
            recent_preds = db.query(Prediction).filter(
                Prediction.prediction_time >= datetime.utcnow() - timedelta(hours=2),
                Prediction.risk_level.in_([AlertSeverity.HIGH, AlertSeverity.CRITICAL]),
            ).order_by(Prediction.overflow_probability.desc()).limit(10).all()

            for p in recent_preds:
                alert_service.create_alert(
                    db,
                    {
                        'node_id': p.node_id,
                        'alert_type': 'overflow_risk',
                        'severity': p.risk_level,
                        'message': f"Predicted {p.risk_level.value} overflow risk at node {p.node_id}",
                        'expected_event_time': p.forecast_time,
                        'metadata': {
                            'prediction_id': p.id,
                            'overflow_probability': p.overflow_probability,
                        },
                        'channels': ['webhook'],
                    }
                )
            alerts = alert_service.get_active_alerts(db)
    else:
        # Get all alerts
        from app.models.models import Alert
        alerts = db.query(Alert).order_by(Alert.triggered_at.desc()).all()
        alerts = [
            {
                'id': a.id,
                'node_id': a.node_id,
                'alert_type': a.alert_type,
                'severity': a.severity.value,
                'message': a.message,
                'triggered_at': a.triggered_at,
                'expected_event_time': a.expected_event_time,
                'acknowledged': a.acknowledged_at is not None,
                'recommended_action': a.recommended_action,
                'metadata': a.alert_metadata
            }
            for a in alerts
        ]
    
    return alerts


@router.post("/", response_model=AlertResponse)
async def create_alert(
    alert_data: AlertCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Create manual alert."""
    alert_service = AlertService()
    
    alert_dict = {
        'node_id': alert_data.node_id,
        'alert_type': alert_data.alert_type,
        'severity': alert_data.severity,
        'message': alert_data.message,
        'recommended_action': alert_data.recommended_action,
        'expected_event_time': alert_data.expected_event_time,
        'channels': alert_data.channels
    }
    
    alert_id = alert_service.create_alert(db, alert_dict)
    
    if not alert_id:
        raise HTTPException(status_code=500, detail="Failed to create alert")
    
    # Send notifications
    NotificationService.send_alert_notification(alert_dict, alert_data.channels)
    
    return {
        'id': alert_id,
        **alert_dict,
        'triggered_at': datetime.utcnow(),
        'acknowledged': False
    }


@router.patch("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Acknowledge alert."""
    alert_service = AlertService()
    
    if not alert_service.acknowledge_alert(db, alert_id):
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return {'status': 'acknowledged', 'alert_id': alert_id}


@router.patch("/{alert_id}/resolve")
async def resolve_alert(
    alert_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Resolve alert."""
    alert_service = AlertService()
    
    if not alert_service.resolve_alert(db, alert_id):
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return {'status': 'resolved', 'alert_id': alert_id}

