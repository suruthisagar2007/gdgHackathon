"""Feature engineering for GNN model."""
import logging
from typing import Dict, List, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.models import Node, Edge, Prediction, WeatherData, Incident

logger = logging.getLogger(__name__)

# Optional ML imports
try:
    import numpy as np
    import pandas as pd
    from sklearn.preprocessing import StandardScaler
    ML_AVAILABLE = True
except ImportError:
    logger.warning("NumPy/Pandas/Scikit-learn not available - feature engineering will be disabled")
    ML_AVAILABLE = False
    np = None
    pd = None
    StandardScaler = None


class FeatureEngineer:
    """Engineer features for GNN model."""
    
    def __init__(self, db: Session):
        self.db = db
        self.scaler = StandardScaler()
    
    def get_node_features(self, node_id: str, lookback_hours: int = 72) -> Dict:
        """
        Extract node-level features.
        Includes time-series and static features.
        """
        node = self.db.query(Node).filter(Node.id == node_id).first()
        if not node:
            return {}
        
        features = {
            # Static features
            'diameter_mm': node.diameter_mm or 0,
            'depth_m': node.depth_m or 0,
            'capacity_lps': node.capacity_lps or 0,
            'age_years': node.age_years or 0,
            'degree_in': node.degree_in,
            'degree_out': node.degree_out,
            'centrality_score': node.centrality_score or 0,
            'is_bottleneck': float(node.is_bottleneck),
            'historical_overflow_count': node.historical_overflow_count,
            'population_density': node.population_density_nearby or 0,
            'is_sensitive_zone': float(node.sensitive_zone),
        }
        
        # Time-series features
        now = datetime.utcnow()
        lookback_start = now - timedelta(hours=lookback_hours)
        
        # Days since last maintenance
        if node.last_desilting_date:
            days_since_desilting = (now - node.last_desilting_date).days
        else:
            days_since_desilting = 999  # Not maintained
        features['days_since_desilting'] = min(days_since_desilting, 365)
        
        # Recent incidents
        recent_incidents = self.db.query(Incident).filter(
            Incident.node_id == node_id,
            Incident.incident_start >= lookback_start
        ).count()
        features['recent_incidents_72h'] = recent_incidents
        
        # Desilting frequency
        if node.desilting_frequency_days:
            features['desilting_freq_days'] = node.desilting_frequency_days
        else:
            features['desilting_freq_days'] = 90  # default
        
        return features
    
    def get_edge_features(self, edge_id: str) -> Dict:
        """Extract edge-level features."""
        edge = self.db.query(Edge).filter(Edge.id == edge_id).first()
        if not edge:
            return {}
        
        features = {
            'length_m': edge.length_m or 0,
            'diameter_mm': edge.diameter_mm or 0,
            'slope_percent': edge.slope_percent or 0,
            'capacity_lps': edge.capacity_lps or 0,
            'age_years': edge.age_years or 0,
            'avg_flow_lps': edge.avg_flow_lps or 0,
            'peak_flow_lps': edge.peak_flow_lps or 0,
            'utilization_ratio': (edge.avg_flow_lps or 0) / (edge.capacity_lps or 1),
            'historical_blockage_count': edge.historical_blockage_count,
            'is_critical': float(edge.is_critical),
        }
        
        return features
    
    def get_rainfall_features(self, latitude: float, longitude: float, lookback_hours: int = 48) -> Dict:
        """Extract rainfall features from weather data."""
        now = datetime.utcnow()
        lookback_start = now - timedelta(hours=lookback_hours)
        
        weather_data = self.db.query(WeatherData).filter(
            WeatherData.latitude >= latitude - 0.01,
            WeatherData.latitude <= latitude + 0.01,
            WeatherData.longitude >= longitude - 0.01,
            WeatherData.longitude <= longitude + 0.01,
            WeatherData.observation_time >= lookback_start,
            WeatherData.is_forecast == False
        ).all()
        
        features = {
            'rainfall_1h_mm': 0,
            'rainfall_3h_mm': 0,
            'rainfall_24h_mm': 0,
            'max_rainfall_intensity': 0,
            'humidity_percent': 0,
            'weather_alert': 0,  # 1 if alert active
        }
        
        if weather_data:
            rainfall_3h = sum(w.rainfall_mm or 0 for w in weather_data[-3:])
            rainfall_24h = sum(w.rainfall_mm or 0 for w in weather_data)
            
            features['rainfall_3h_mm'] = rainfall_3h
            features['rainfall_24h_mm'] = rainfall_24h
            features['max_rainfall_intensity'] = max(
                w.rainfall_intensity_mmph or 0 for w in weather_data
            )
            features['humidity_percent'] = np.mean(
                [w.humidity_percent or 0 for w in weather_data]
            )
            features['weather_alert'] = float(
                any(w.weather_alert for w in weather_data if w.weather_alert)
            )
        else:
            # Fallback to latest city-wide weather when no nearby point is available.
            fallback_weather = self.db.query(WeatherData).filter(
                WeatherData.observation_time >= lookback_start,
                WeatherData.is_forecast == False
            ).order_by(WeatherData.observation_time.desc()).limit(24).all()
            if fallback_weather:
                features['rainfall_3h_mm'] = sum(w.rainfall_mm or 0 for w in fallback_weather[:3])
                features['rainfall_24h_mm'] = sum(w.rainfall_mm or 0 for w in fallback_weather)
                features['max_rainfall_intensity'] = max(
                    (w.rainfall_intensity_mmph or 0) for w in fallback_weather
                )
                features['humidity_percent'] = np.mean(
                    [w.humidity_percent or 0 for w in fallback_weather]
                )
                features['weather_alert'] = float(
                    any(w.weather_alert for w in fallback_weather if w.weather_alert)
                )
        
        return features
    
    def get_lagged_features(self, node_id: str, lags: List[int] = [1, 3, 6, 12]) -> Dict:
        """Extract lagged overflow probability features."""
        features = {}
        
        predictions = self.db.query(Prediction).filter(
            Prediction.node_id == node_id
        ).order_by(Prediction.prediction_time.desc()).limit(max(lags) + 1).all()
        
        if predictions:
            probs = [p.overflow_probability for p in reversed(predictions)]
            for lag in lags:
                if len(probs) > lag:
                    features[f'overflow_prob_lag_{lag}h'] = probs[-lag]
                else:
                    features[f'overflow_prob_lag_{lag}h'] = 0
        
        return features
    
    def create_temporal_features(self) -> Dict:
        """Create temporal features (time of day, seasonality)."""
        now = datetime.utcnow()
        
        features = {
            'hour_of_day': now.hour / 24,
            'day_of_week': now.weekday() / 7,
            'month': now.month / 12,
            'is_monsoon': float(now.month in [6, 7, 8, 9]),  # June-Sept for India
        }
        
        return features
    
    def normalize_features(self, features_dict: Dict) -> Dict:
        """Normalize features to [0, 1]."""
        feature_array = np.array(list(features_dict.values())).reshape(1, -1)
        normalized = self.scaler.fit_transform(feature_array)
        return dict(zip(features_dict.keys(), normalized[0]))
