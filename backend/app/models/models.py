"""SQLAlchemy database models for Vaigai-Sense."""
from sqlalchemy import Column, String, Float, Integer, DateTime, Boolean, JSON, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.core.database import Base


class NodeType(str, enum.Enum):
    """Types of drainage nodes."""
    JUNCTION = "junction"
    MANHOLE = "manhole"
    PUMPING_STATION = "pumping_station"
    OUTFALL = "outfall"
    TREATMENT_PLANT = "treatment_plant"


class InfrastructureMaterial(str, enum.Enum):
    """Material types of drainage infrastructure."""
    CONCRETE = "concrete"
    RCC = "rcc"
    BRICK = "brick"
    METAL = "metal"
    PLASTIC = "plastic"
    STONE = "stone"
    UNKNOWN = "unknown"


class AlertSeverity(str, enum.Enum):
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Node(Base):
    """Drainage network node (junction, manhole, etc.)."""
    __tablename__ = "nodes"
    
    id = Column(String(255), primary_key=True)  # Unique node identifier
    node_type = Column(Enum(NodeType), nullable=False)
    name = Column(String(255), nullable=True)
    ward = Column(String(255), nullable=True)
    street = Column(String(255), nullable=True)
    
    # Geographic coordinates (latitude/longitude)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    
    # Physical attributes
    diameter_mm = Column(Float, nullable=True)  # mm
    depth_m = Column(Float, nullable=True)      # meters
    material = Column(Enum(InfrastructureMaterial), default=InfrastructureMaterial.UNKNOWN)
    age_years = Column(Integer, nullable=True)
    capacity_lps = Column(Float, nullable=True)  # liters per second
    
    # Maintenance history
    desilting_frequency_days = Column(Integer, nullable=True)
    last_desilting_date = Column(DateTime, nullable=True)
    last_inspection_date = Column(DateTime, nullable=True)
    
    # Risk indicators
    historical_overflow_count = Column(Integer, default=0)
    population_density_nearby = Column(Float, nullable=True)
    sensitive_zone = Column(Boolean, default=False)  # Market, hospital, school, etc.
    
    # Graph properties
    degree_in = Column(Integer, default=0)
    degree_out = Column(Integer, default=0)
    centrality_score = Column(Float, nullable=True)
    is_bottleneck = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    extra_data = Column(JSON, nullable=True)
    
    # Relationships
    incoming_edges = relationship("Edge", foreign_keys="Edge.target_node_id", back_populates="target_node")
    outgoing_edges = relationship("Edge", foreign_keys="Edge.source_node_id", back_populates="source_node")
    predictions = relationship("Prediction", back_populates="node")
    incidents = relationship("Incident", back_populates="node")


class Edge(Base):
    """Drainage network edge (pipe segment)."""
    __tablename__ = "edges"
    
    id = Column(String(255), primary_key=True)  # Unique edge identifier
    source_node_id = Column(String(255), ForeignKey("nodes.id"), nullable=False)
    target_node_id = Column(String(255), ForeignKey("nodes.id"), nullable=False)
    
    # Physical attributes
    length_m = Column(Float, nullable=True)
    diameter_mm = Column(Float, nullable=True)
    slope_percent = Column(Float, nullable=True)
    material = Column(Enum(InfrastructureMaterial), default=InfrastructureMaterial.UNKNOWN)
    age_years = Column(Integer, nullable=True)
    capacity_lps = Column(Float, nullable=True)
    
    # Maintenance
    desilting_frequency_days = Column(Integer, nullable=True)
    last_desilting_date = Column(DateTime, nullable=True)
    
    # Flow properties
    avg_flow_lps = Column(Float, nullable=True)
    peak_flow_lps = Column(Float, nullable=True)
    flow_direction = Column(String(255), default="forward")  # forward/reverse/bidirectional
    
    # Risk
    historical_blockage_count = Column(Integer, default=0)
    is_critical = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    source_node = relationship("Node", foreign_keys=[source_node_id], back_populates="outgoing_edges")
    target_node = relationship("Node", foreign_keys=[target_node_id], back_populates="incoming_edges")


class Prediction(Base):
    """Overflow risk prediction for a node at a specific time."""
    __tablename__ = "predictions"
    
    id = Column(String(255), primary_key=True)
    node_id = Column(String(255), ForeignKey("nodes.id"), nullable=False)
    
    # Prediction metadata
    prediction_time = Column(DateTime, nullable=False)  # When prediction was made
    forecast_time = Column(DateTime, nullable=False)    # Time the forecast is for
    hours_ahead = Column(Integer, nullable=False)        # 1-24 hours
    
    # Model outputs
    overflow_probability = Column(Float, nullable=False)  # 0-1
    risk_level = Column(Enum(AlertSeverity), nullable=False)
    confidence = Column(Float, nullable=True)  # Model confidence
    
    # Contributing factors
    contributing_features = Column(JSON, nullable=True)  # Top features
    
    # Metadata
    model_version = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    node = relationship("Node", back_populates="predictions")


class Incident(Base):
    """Overflow or blockage incident record."""
    __tablename__ = "incidents"
    
    id = Column(String(255), primary_key=True)
    node_id = Column(String(255), ForeignKey("nodes.id"), nullable=False)
    
    # Incident details
    incident_type = Column(String(255), nullable=False)  # overflow, blockage, backup, etc.
    severity = Column(Enum(AlertSeverity), nullable=False)
    incident_start = Column(DateTime, nullable=False)
    incident_end = Column(DateTime, nullable=True)
    
    # Impact
    description = Column(Text, nullable=True)
    area_affected = Column(String(255), nullable=True)  # Ward/street names
    estimated_volume_liters = Column(Float, nullable=True)
    
    # Analysis
    root_cause = Column(String(255), nullable=True)
    was_predicted = Column(Boolean, default=False)
    prediction_leads_hours = Column(Float, nullable=True)
    
    # Resolution
    resolved = Column(Boolean, default=False)
    resolution_action = Column(String(255), nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Metadata
    reported_by = Column(String(255), nullable=True)
    data_source = Column(String(255), nullable=True)  # field_report, sensor, complaint, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    node = relationship("Node", back_populates="incidents")


class WeatherData(Base):
    """Weather observation and forecast data."""
    __tablename__ = "weather_data"
    
    id = Column(String(255), primary_key=True)
    
    # Spatio-temporal
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    observation_time = Column(DateTime, nullable=False)
    
    # Measurements
    rainfall_mm = Column(Float, nullable=True)
    rainfall_cumulative_24h_mm = Column(Float, nullable=True)
    rainfall_intensity_mmph = Column(Float, nullable=True)
    humidity_percent = Column(Float, nullable=True)
    wind_speed_kmph = Column(Float, nullable=True)
    wind_direction_deg = Column(Float, nullable=True)
    temperature_celsius = Column(Float, nullable=True)
    pressure_hpa = Column(Float, nullable=True)
    
    # Alerts
    weather_alert = Column(String(255), nullable=True)  # heavy_rain, thunderstorm, etc.
    alert_confidence = Column(Float, nullable=True)
    
    # Metadata
    data_source = Column(String(255), nullable=False)  # openweathermap, imd, local_station
    is_forecast = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Alert(Base):
    """System alert for potential or ongoing incidents."""
    __tablename__ = "alerts"
    
    id = Column(String(255), primary_key=True)
    
    # Alert details
    node_id = Column(String(255), ForeignKey("nodes.id"), nullable=True)
    alert_type = Column(String(255), nullable=False)  # overflow_risk, threshold_breach, model_drift, etc.
    severity = Column(Enum(AlertSeverity), nullable=False)
    
    # Timing
    triggered_at = Column(DateTime, default=datetime.utcnow)
    expected_event_time = Column(DateTime, nullable=True)
    acknowledged_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # Content
    message = Column(Text, nullable=False)
    recommended_action = Column(Text, nullable=True)
    alert_metadata = Column(JSON, nullable=True)
    
    # Delivery
    channels_sent = Column(JSON, default=[])  # email, sms, webhook, etc.
    recipients = Column(JSON, nullable=True)
    
    # Escalation
    escalation_level = Column(Integer, default=0)
    escalated_at = Column(DateTime, nullable=True)


class User(Base):
    """System user for authentication and authorization."""
    __tablename__ = "users"
    
    id = Column(String(255), primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    username = Column(String(255), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    
    # Profile
    full_name = Column(String(255), nullable=True)
    phone = Column(String(255), nullable=True)
    
    # Roles & permissions
    roles = Column(JSON, default=["user"])  # admin, operator, analyst, viewer
    ward_access = Column(JSON, nullable=True)  # NULL = all wards
    
    # Status
    is_active = Column(Boolean, default=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(Base):
    """Audit trail for system actions."""
    __tablename__ = "audit_logs"
    
    id = Column(String(255), primary_key=True)
    
    # Action
    action = Column(String(255), nullable=False)  # create, update, delete, alert_sent, etc.
    resource_type = Column(String(255), nullable=False)  # node, edge, prediction, alert, etc.
    resource_id = Column(String(255), nullable=True)
    
    # User & context
    user_id = Column(String(255), nullable=True)
    ip_address = Column(String(255), nullable=True)
    user_agent = Column(String(255), nullable=True)
    
    # Changes
    old_values = Column(JSON, nullable=True)
    new_values = Column(JSON, nullable=True)
    
    # Metadata
    timestamp = Column(DateTime, default=datetime.utcnow)
    description = Column(Text, nullable=True)
