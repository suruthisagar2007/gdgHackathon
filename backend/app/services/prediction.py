"""Prediction service using GNN model."""
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Prediction, AlertSeverity, Node, WeatherData
from app.ml.features import FeatureEngineer
from app.services.alerting import AlertService
from app.core.config import settings
import uuid
import numpy as np

# Optional torch imports
try:
    from torch_geometric.data import Data
    import torch
    TORCH_AVAILABLE = True
except Exception:
    TORCH_AVAILABLE = False
    Data = None
    torch = None

logger = logging.getLogger(__name__)


class PredictionService:
    """Generate overflow predictions for drainage network."""
    
    def __init__(self, db: Session):
        self.db = db
        self.feature_engineer = FeatureEngineer(db)
        self.alert_service = AlertService()
    
    def run_citywide_forecast(self) -> Dict:
        """Run 24-hour forecast for entire city."""
        logger.info("Starting citywide forecast")
        
        try:
            # Load model
            all_nodes = self.db.query(Node).all()
            if not all_nodes:
                logger.error("No nodes found in database")
                return {'status': 'error', 'message': 'No nodes in database'}
            
            # TODO: Build graph from database
            # For now, mock implementation
            
            results = {
                'timestamp': datetime.utcnow(),
                'total_nodes': len(all_nodes),
                'predictions_generated': 0,
                'critical_nodes': [],
                'high_risk_nodes': []
            }
            
            # Generate predictions for each node
            for node in all_nodes:
                prediction = self._predict_node_24h(node.id)
                if prediction:
                    results['predictions_generated'] += 1
                    if prediction['max_risk'] == AlertSeverity.CRITICAL.value:
                        results['critical_nodes'].append(node.id)
                    elif prediction['max_risk'] == AlertSeverity.HIGH.value:
                        results['high_risk_nodes'].append(node.id)

                    # Auto-create alerts for medium+ risk if not in cooldown
                    max_probability = prediction.get('max_probability', 0)
                    if self.alert_service.should_trigger_alert(self.db, node.id, max_probability):
                        severity = self.alert_service.determine_risk_level(max_probability)
                        self.alert_service.create_alert(
                            self.db,
                            {
                                'node_id': node.id,
                                'alert_type': 'overflow_risk',
                                'severity': severity,
                                'message': f"Overflow risk elevated at node {node.id} ({severity.value})",
                                'recommended_action': 'Inspect node and prepare desilting response team',
                                'expected_event_time': datetime.utcnow() + timedelta(hours=1),
                                'metadata': {
                                    'max_probability': max_probability,
                                    'max_risk': prediction.get('max_risk')
                                },
                                'channels': ['webhook']
                            }
                        )
            
            logger.info(f"Forecast complete: {results['predictions_generated']} nodes predicted")
            return results
        
        except Exception as e:
            logger.error(f"Error in citywide forecast: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _predict_node_24h(self, node_id: str) -> Optional[Dict]:
        """
        Generate 24-hour ahead predictions for a single node.
        """
        try:
            node = self.db.query(Node).filter(Node.id == node_id).first()
            if not node:
                return None
            
            # Extract features
            node_features = self.feature_engineer.get_node_features(node_id)
            rainfall_features = self.feature_engineer.get_rainfall_features(
                node.latitude, node.longitude
            )
            temporal_features = self.feature_engineer.create_temporal_features()
            lagged_features = self.feature_engineer.get_lagged_features(node_id)
            
            # Combine features
            all_features = {
                **node_features,
                **rainfall_features,
                **temporal_features,
                **lagged_features
            }
            
            # Generate predictions for each hour (1-24)
            predictions_24h = []
            max_prob = 0
            max_risk_level = AlertSeverity.LOW.value
            
            for hours_ahead in range(1, 25):
                # Mock prediction (in production, use actual GNN)
                # This is simplified - actual implementation would use model
                prob = self._mock_predict_probability(all_features, hours_ahead)
                
                risk_level = self.alert_service.determine_risk_level(prob)
                
                # Store prediction
                prediction_record = Prediction(
                    id=str(uuid.uuid4()),
                    node_id=node_id,
                    prediction_time=datetime.utcnow(),
                    forecast_time=datetime.utcnow() + timedelta(hours=hours_ahead),
                    hours_ahead=hours_ahead,
                    overflow_probability=prob,
                    risk_level=risk_level,
                    confidence=0.85,  # Mock confidence
                    contributing_features={
                        'rainfall_24h_mm': rainfall_features.get('rainfall_24h_mm'),
                        'is_bottleneck': node_features.get('is_bottleneck'),
                        'days_since_desilting': node_features.get('days_since_desilting')
                    }
                )
                
                self.db.add(prediction_record)
                predictions_24h.append({
                    'hours_ahead': hours_ahead,
                    'probability': prob,
                    'risk_level': risk_level.value
                })
                
                max_prob = max(max_prob, prob)
                if risk_level.value in [AlertSeverity.CRITICAL.value, AlertSeverity.HIGH.value]:
                    max_risk_level = risk_level.value
            
            self.db.commit()
            
            return {
                'node_id': node_id,
                'predictions': predictions_24h,
                'max_probability': max_prob,
                'max_risk': max_risk_level
            }
        
        except Exception as e:
            logger.error(f"Error predicting node {node_id}: {e}")
            return None
    
    def _mock_predict_probability(self, features: Dict, hours_ahead: int) -> float:
        """
        Mock prediction function (replace with actual GNN inference).
        """
        # Simple heuristic: high rainfall + bottleneck = high risk
        rainfall_factor = min(features.get('rainfall_24h_mm', 0) / 100, 1.0)
        bottleneck_factor = features.get('is_bottleneck', 0) * 0.3
        maintenance_factor = min(features.get('days_since_desilting', 0) / 180, 0.3)
        
        # Decay risk over 24 hours if no new rainfall
        decay = 0.95 ** (hours_ahead - 1)
        
        base_prob = rainfall_factor * 0.6 + bottleneck_factor + maintenance_factor
        final_prob = min(base_prob * decay, 1.0)
        
        return final_prob
    
    def get_node_forecast(self, node_id: str) -> Optional[Dict]:
        """Get 24-hour forecast for specific node."""
        try:
            predictions = self.db.query(Prediction).filter(
                Prediction.node_id == node_id,
                Prediction.prediction_time >= datetime.utcnow() - timedelta(hours=1)
            ).order_by(Prediction.forecast_time).all()
            
            if not predictions:
                return None
            
            latest_prediction_time = max(p.prediction_time for p in predictions)
            
            return {
                'node_id': node_id,
                'prediction_time': latest_prediction_time,
                'forecast': [
                    {
                        'forecast_time': p.forecast_time,
                        'hours_ahead': p.hours_ahead,
                        'overflow_probability': p.overflow_probability,
                        'risk_level': p.risk_level.value,
                        'confidence': p.confidence
                    }
                    for p in predictions if p.prediction_time == latest_prediction_time
                ]
            }
        except Exception as e:
            logger.error(f"Error getting forecast for {node_id}: {e}")
            return None
    
    def get_critical_nodes(self) -> List[str]:
        """Get nodes with critical overflow risk in next 3 hours."""
        try:
            critical_predictions = self.db.query(Prediction).filter(
                Prediction.risk_level == AlertSeverity.CRITICAL,
                Prediction.forecast_time <= datetime.utcnow() + timedelta(hours=3),
                Prediction.forecast_time >= datetime.utcnow()
            ).all()
            
            return list(set(p.node_id for p in critical_predictions))
        except Exception as e:
            logger.error(f"Error getting critical nodes: {e}")
            return []
