"""API routes for predictions and forecasts."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
from app.core.database import get_db
from app.schemas.schemas import PredictionResponse, ForecastSummary, CityForecast, AlertResponse
from app.services.prediction import PredictionService
from app.models.models import Node, Prediction, AlertSeverity, Alert

router = APIRouter(prefix="/api/predictions", tags=["predictions"])


@router.post("/forecast/city")
async def trigger_citywide_forecast(db: Session = Depends(get_db)):
    """
    Trigger 24-hour citywide forecast.
    Runs full graph neural network prediction for all nodes.
    """
    prediction_service = PredictionService(db)
    result = prediction_service.run_citywide_forecast()
    
    if result.get('status') == 'error':
        raise HTTPException(status_code=500, detail=result.get('message'))
    
    return result


@router.get("/forecast/node/{node_id}", response_model=ForecastSummary)
async def get_node_forecast(node_id: str, db: Session = Depends(get_db)):
    """Get 24-hour forecast for specific node."""
    node = db.query(Node).filter(Node.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    
    prediction_service = PredictionService(db)
    forecast = prediction_service.get_node_forecast(node_id)
    
    if not forecast:
        raise HTTPException(status_code=404, detail="No forecast available")
    
    # Find max risk in 24h
    max_risk = AlertSeverity.LOW
    max_prob = 0
    for pred in forecast['forecast']:
        if pred['overflow_probability'] > max_prob:
            max_prob = pred['overflow_probability']
            max_risk = AlertSeverity[pred['risk_level'].upper()]
    
    # Days since desilting
    if node.last_desilting_date:
        days_since = (datetime.utcnow() - node.last_desilting_date).days
    else:
        days_since = None
    
    return ForecastSummary(
        node_id=node_id,
        node_name=node.name,
        current_risk_level=max_risk,
        max_risk_24h=max_risk,
        max_probability_24h=max_prob,
        predictions_24h=[
            PredictionResponse(
                id="mock_id",
                node_id=node_id,
                prediction_time=datetime.utcnow(),
                forecast_time=p['forecast_time'],
                hours_ahead=p['hours_ahead'],
                overflow_probability=p['overflow_probability'],
                risk_level=p['risk_level'],
                confidence=p.get('confidence'),
                contributing_features=None,
                model_version=None,
                created_at=datetime.utcnow()
            )
            for p in forecast['forecast']
        ],
        desilting_recommended=max_prob > 0.6,
        last_desilting_days_ago=days_since
    )


@router.get("/forecast/city", response_model=CityForecast)
async def get_city_forecast(db: Session = Depends(get_db)):
    """
    Get citywide forecast summary.
    Shows critical nodes and weather alerts.
    """
    try:
        prediction_service = PredictionService(db)

        # Ensure we always have fresh predictions for dashboard consumption.
        recent_predictions = db.query(Prediction).filter(
            Prediction.prediction_time >= datetime.utcnow() - timedelta(hours=1)
        ).count()
        if recent_predictions == 0:
            trigger_result = prediction_service.run_citywide_forecast()
            if trigger_result.get('status') == 'error':
                raise HTTPException(status_code=500, detail=trigger_result.get('message'))

        critical_nodes = prediction_service.get_critical_nodes()

        # Get high-risk nodes (next 24 hours)
        from app.models.models import Prediction as PredictionModel

        high_risk_predictions = db.query(PredictionModel).filter(
            PredictionModel.risk_level == AlertSeverity.HIGH,
            PredictionModel.forecast_time <= datetime.utcnow() + timedelta(hours=24),
            PredictionModel.forecast_time >= datetime.utcnow()
        ).all()

        high_risk_nodes = list(set(p.node_id for p in high_risk_predictions if p.node_id))

        # Get weather alerts
        from app.services.weather import WeatherService
        weather_service = WeatherService()
        weather_alerts = weather_service.check_weather_alerts(db)
        alert_messages = [a.get('alert_type', 'Unknown') for a in weather_alerts]

        # Total nodes
        total_nodes = db.query(Node).count()

        # Fallback: if no nodes or predictions, return empty CityForecast
        if total_nodes == 0:
            return CityForecast(
                generated_at=datetime.utcnow(),
                total_nodes=0,
                nodes_at_risk=0,
                critical_nodes=[],
                high_risk_nodes=[],
                weather_alerts=[],
                recommended_actions=[]
            )

        return CityForecast(
            generated_at=datetime.utcnow(),
            total_nodes=total_nodes,
            nodes_at_risk=len(set(critical_nodes).union(high_risk_nodes)),
            critical_nodes=critical_nodes,
            high_risk_nodes=high_risk_nodes,
            weather_alerts=alert_messages,
            recommended_actions=[
                "Increase monitoring frequency",
                "Pre-position desilting teams",
                "Activate emergency protocols if rainfall continues"
            ] if critical_nodes else []
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to build city forecast: {str(e)}")


@router.get("/risk-analysis")
async def get_risk_analysis(db: Session = Depends(get_db)):
    """
    Get consolidated risk analysis for dashboard:
    - latest forecast distribution by risk
    - critical/high node lists
    - top risky nodes
    - active alert counts
    """
    latest_prediction_time = db.query(Prediction.prediction_time).order_by(
        Prediction.prediction_time.desc()
    ).first()

    if not latest_prediction_time:
        return {
            "generated_at": datetime.utcnow(),
            "total_nodes_analyzed": 0,
            "risk_distribution": {"low": 0, "medium": 0, "high": 0, "critical": 0},
            "critical_nodes": [],
            "high_risk_nodes": [],
            "top_risky_nodes": [],
            "active_alerts": {"total": 0, "critical": 0, "high": 0},
        }

    latest_ts = latest_prediction_time[0]
    latest_predictions = db.query(Prediction).filter(
        Prediction.prediction_time == latest_ts
    ).all()

    by_risk = {"low": 0, "medium": 0, "high": 0, "critical": 0}
    node_max_prob = {}
    critical_nodes = set()
    high_nodes = set()

    for p in latest_predictions:
        risk = p.risk_level.value
        if risk in by_risk:
            by_risk[risk] += 1

        if p.node_id not in node_max_prob or p.overflow_probability > node_max_prob[p.node_id]:
            node_max_prob[p.node_id] = p.overflow_probability

        if risk == AlertSeverity.CRITICAL.value:
            critical_nodes.add(p.node_id)
        elif risk == AlertSeverity.HIGH.value:
            high_nodes.add(p.node_id)

    top_nodes = sorted(node_max_prob.items(), key=lambda x: x[1], reverse=True)[:10]

    active_alerts = db.query(Alert).filter(Alert.resolved_at.is_(None)).all()
    active_total = len(active_alerts)
    active_critical = len([a for a in active_alerts if a.severity == AlertSeverity.CRITICAL])
    active_high = len([a for a in active_alerts if a.severity == AlertSeverity.HIGH])

    return {
        "generated_at": datetime.utcnow(),
        "forecast_timestamp": latest_ts,
        "total_nodes_analyzed": len(node_max_prob),
        "risk_distribution": by_risk,
        "critical_nodes": sorted(list(critical_nodes)),
        "high_risk_nodes": sorted(list(high_nodes)),
        "top_risky_nodes": [
            {"node_id": node_id, "max_probability": prob}
            for node_id, prob in top_nodes
        ],
        "active_alerts": {
            "total": active_total,
            "critical": active_critical,
            "high": active_high,
        },
    }


@router.get("/historical/{node_id}")
async def get_historical_predictions(
    node_id: str,
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Get historical predictions for accuracy analysis."""
    if days < 1 or days > 90:
        raise HTTPException(status_code=400, detail="Days must be between 1 and 90")
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    predictions = db.query(Prediction).filter(
        Prediction.node_id == node_id,
        Prediction.created_at >= cutoff
    ).order_by(Prediction.created_at).all()
    
    if not predictions:
        raise HTTPException(status_code=404, detail="No historical predictions found")
    
    return {
        'node_id': node_id,
        'period_days': days,
        'total_predictions': len(predictions),
        'predictions': [
            {
                'prediction_time': p.prediction_time,
                'forecast_time': p.forecast_time,
                'hours_ahead': p.hours_ahead,
                'overflow_probability': p.overflow_probability,
                'risk_level': p.risk_level.value,
                'confidence': p.confidence
            }
            for p in predictions
        ]
    }


@router.get("/stats")
async def get_prediction_stats(db: Session = Depends(get_db)):
    """Get prediction model statistics."""
    from app.services.prediction import PredictionService
    
    total_predictions = db.query(Prediction).count()
    
    # Statistics by risk level
    by_risk = {}
    for severity in AlertSeverity:
        count = db.query(Prediction).filter(
            Prediction.risk_level == severity
        ).count()
        by_risk[severity.value] = count
    
    # Average confidence
    avg_confidence = db.query(Prediction).average(Prediction.confidence)
    
    return {
        'total_predictions': total_predictions,
        'by_risk_level': by_risk,
        'average_confidence': avg_confidence or 0,
        'last_updated': datetime.utcnow()
    }
