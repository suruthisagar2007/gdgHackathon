"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict
from enum import Enum


class NodeType(str, Enum):
    JUNCTION = "junction"
    MANHOLE = "manhole"
    PUMPING_STATION = "pumping_station"
    OUTFALL = "outfall"
    TREATMENT_PLANT = "treatment_plant"


class AlertSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# Node Schemas
class NodeBase(BaseModel):
    """Base node schema."""
    id: str
    node_type: NodeType
    name: Optional[str] = None
    ward: Optional[str] = None
    street: Optional[str] = None
    latitude: float
    longitude: float
    diameter_mm: Optional[float] = None
    depth_m: Optional[float] = None
    capacity_lps: Optional[float] = None


class NodeCreate(NodeBase):
    """Schema for creating a node."""
    pass


class NodeUpdate(BaseModel):
    """Schema for updating a node."""
    name: Optional[str] = None
    last_desilting_date: Optional[datetime] = None
    last_inspection_date: Optional[datetime] = None
    diameter_mm: Optional[float] = None
    depth_m: Optional[float] = None
    capacity_lps: Optional[float] = None


class NodeResponse(NodeBase):
    """Schema for node response."""
    degree_in: int
    degree_out: int
    centrality_score: Optional[float]
    is_bottleneck: bool
    historical_overflow_count: int
    last_desilting_date: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


# Prediction Schemas
class PredictionBase(BaseModel):
    """Base prediction schema."""
    node_id: str
    forecast_time: datetime
    hours_ahead: int
    overflow_probability: float = Field(..., ge=0, le=1)
    risk_level: AlertSeverity


class PredictionCreate(PredictionBase):
    """Schema for creating a prediction."""
    pass


class PredictionResponse(PredictionBase):
    """Schema for prediction response."""
    id: str
    prediction_time: datetime
    confidence: Optional[float]
    contributing_features: Optional[Dict]
    model_version: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class PredictionBatch(BaseModel):
    """Batch prediction response."""
    node_id: str
    predictions: List[PredictionResponse]
    
    class Config:
        from_attributes = True


# Alert Schemas
class AlertCreate(BaseModel):
    """Schema for creating an alert."""
    node_id: Optional[str] = None
    alert_type: str
    severity: AlertSeverity
    message: str
    recommended_action: Optional[str] = None
    expected_event_time: Optional[datetime] = None
    channels: List[str] = ["email", "webhook"]


class AlertResponse(AlertCreate):
    """Schema for alert response."""
    id: str
    triggered_at: datetime
    acknowledged_at: Optional[datetime]
    metadata: Optional[Dict]
    
    class Config:
        from_attributes = True


# Incident Schemas
class IncidentCreate(BaseModel):
    """Schema for creating an incident."""
    node_id: str
    incident_type: str
    severity: AlertSeverity
    incident_start: datetime
    description: Optional[str] = None
    estimated_volume_liters: Optional[float] = None
    data_source: str = "field_report"


class IncidentResponse(IncidentCreate):
    """Schema for incident response."""
    id: str
    incident_end: Optional[datetime]
    resolved: bool
    was_predicted: bool
    prediction_leads_hours: Optional[float]
    created_at: datetime
    
    class Config:
        from_attributes = True


# Weather Schemas
class WeatherDataResponse(BaseModel):
    """Schema for weather data response."""
    id: str
    latitude: float
    longitude: float
    observation_time: datetime
    rainfall_mm: Optional[float]
    rainfall_cumulative_24h_mm: Optional[float]
    humidity_percent: Optional[float]
    temperature_celsius: Optional[float]
    weather_alert: Optional[str]
    data_source: str
    
    class Config:
        from_attributes = True


# Forecast Summary Schemas
class ForecastSummary(BaseModel):
    """High-level forecast summary for a node."""
    node_id: str
    node_name: Optional[str]
    current_risk_level: AlertSeverity
    max_risk_24h: AlertSeverity
    max_probability_24h: float
    predictions_24h: List[PredictionResponse]
    desilting_recommended: bool
    last_desilting_days_ago: Optional[int]


class CityForecast(BaseModel):
    """City-wide forecast summary."""
    generated_at: datetime
    total_nodes: int
    nodes_at_risk: int
    critical_nodes: List[str]
    high_risk_nodes: List[str]
    weather_alerts: List[str]
    recommended_actions: List[str]


# User Schemas
class UserCreate(BaseModel):
    """Schema for creating a user."""
    email: str
    username: str
    password: str
    full_name: str


class UserLogin(BaseModel):
    """Schema for user login."""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Schema for authentication token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
