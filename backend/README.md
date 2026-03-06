# Vaigai-Sense Backend

Complete REST API backend for AI-powered digital twin drainage network prediction system.

## Architecture

### Components

- **FastAPI**: High-performance REST API framework
- **PostgreSQL + PostGIS**: Geospatial database with drainage network topology
- **PyTorch + PyTorch Geometric**: Graph Neural Network for spatio-temporal forecasting
- **Celery + Redis**: Async task processing and caching
- **APScheduler**: Scheduled forecasting and data refresh
- **SQLAlchemy**: ORM for database models

### Key Features

1. **Graph Neural Network** (GNN)
   - Multi-layer GAT (Graph Attention Network)
   - 24-hour ahead overflow prediction
   - Spatio-temporal feature integration

2. **Data Pipeline**
   - GIS data ingestion (GeoJSON/Shapefile)
   - Weather API integration
   - Feature engineering (rainfall, maintenance, graph properties)
   - Data quality validation

3. **Prediction Service**
   - Citywide hourly forecasts
   - Per-node 24-hour predictions
   - Multiple risk levels (Low/Medium/High/Critical)
   - Confidence scores and explainability

4. **Alert & Notification**
   - Risk-based alerting system
   - Multi-channel notifications (email, SMS, webhook)
   - Alert lifecycle management (triggered → acknowledged → resolved)

5. **API Endpoints**
   - `/api/predictions/*` - Forecast management
   - `/api/alerts/*` - Alert operations
   - `/api/nodes/*` - Network topology
   - `/api/auth/*` - User authentication

6. **Background Tasks** (Celery)
   - Weather data fetching (hourly)
   - Hourly citywide forecasts
   - Alert triggering
   - Data cleanup

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 13+ with PostGIS extension
- Redis 6+
- Docker & Docker Compose (optional)

### Installation

```bash
# Clone repository
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings (API keys, database URL, etc.)
```

### Database Setup

```bash
# Create database
createdb vaigai_sense

# Enable PostGIS extension
psql -d vaigai_sense -c "CREATE EXTENSION IF NOT EXISTS postgis"

# Run migrations (SQLAlchemy auto-creates tables)
python -c "from app.core.database import init_db; init_db()"

# Load sample data
python setup.py
```

### Run Locally

```bash
# Start Redis
redis-server

# Start backend API
uvicorn app.main:app --reload --port 8000

# In separate terminal: Start Celery worker
celery -A app.workers.tasks worker --loglevel=info

# In another terminal: Start Celery Beat (scheduler)
celery -A app.workers.tasks beat --loglevel=info
```

API will be available at `http://localhost:8000`
Interactive docs: `http://localhost:8000/docs`

### Docker Deployment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f backend

# Stop services
docker-compose down
```

## API Endpoints

### Authentication

```
POST /api/auth/register - Register new user
POST /api/auth/login - Login and get JWT token
GET /api/auth/me - Get current user info
```

### Predictions & Forecasts

```
POST /api/predictions/forecast/city - Trigger citywide forecast
GET /api/predictions/forecast/city - Get citywide forecast summary
GET /api/predictions/forecast/node/{node_id} - Get node 24-hour forecast
GET /api/predictions/historical/{node_id} - Get historical predictions
GET /api/predictions/stats - Get model statistics
```

### Alerts

```
GET /api/alerts/ - List active alerts
POST /api/alerts/ - Create manual alert
PATCH /api/alerts/{alert_id}/acknowledge - Acknowledge alert
PATCH /api/alerts/{alert_id}/resolve - Resolve alert
```

### Nodes

```
GET /api/nodes/ - List drainage nodes (with filters)
GET /api/nodes/{node_id} - Get node details
POST /api/nodes/ - Create node
PATCH /api/nodes/{node_id} - Update node
GET /api/nodes/{node_id}/connectivity - Get connectivity info
GET /api/nodes/{node_id}/maintenance-history - Get maintenance history
```

## Data Models

### Core Entities

- **Node**: Junction, manhole, pumping station, outfall, treatment plant
- **Edge**: Pipe segment connecting two nodes
- **Prediction**: Overflow probability for node at specific time
- **Alert**: Risk notification sent to teams
- **Incident**: Actual overflow/blockage event
- **WeatherData**: Rainfall and atmospheric observations
- **User**: System users with role-based access

### Feature Engineering

For each 24-hour forecast, system extracts:
- **Node features**: Diameter, depth, capacity, age, connectivity metrics
- **Rainfall features**: 1h/3h/24h precipitation, intensity, alerts
- **Graph features**: Degree, centrality, bottleneck status, downstream nodes
- **Temporal features**: Hour of day, seasonality, monsoon season
- **Maintenance features**: Days since desilting, routine frequency

## Background Tasks

### Hourly Tasks

1. **Fetch Weather Data** (top of each hour)
   - Pulls current + 24h forecast from OpenWeather API
   - Stores in database for model consumption

2. **Run Citywide Forecast** (top of each hour)
   - Executes GNN inference on entire network
   - Generates 24-hour predictions per node
   - Triggers alerts if probabilities exceed thresholds

### Triggers

- **Alert Triggered**: Risk probability > 0.5 (medium threshold)
- **SMS/Email Sent**: Risk level is High or Critical
- **Escalation**: Alert unresolved for >1 hour

### Daily Tasks

- **Data Cleanup**: Delete predictions >30 days, weather >7 days
- **Model Retraining**: Weekly recalibration (if enabled)

## Model Training

### Prepare Training Data

```python
from app.ml.features import FeatureEngineer
from app.data.ingester import DataIngester

# 1. Ingest historical GIS topology + incident logs
ingester = DataIngester()
ingester.load_geojson('data/drainage_network.geojson')

# 2. Merge with weather observations and incident labels
# 3. Engineer features for graph + time-series

# 4. Train GNN
from app.ml.model import DrainageGNNModel
model = DrainageGNNModel(input_dim=32, hidden_dim=64)
# Training code...

# 5. Save model
model_manager.save_model()
```

## Configuration

Key settings in `.env`:

```
# API & Security
DEBUG=False
SECRET_KEY=<strong-secret>
ALGORITHM=HS256

# Database (PostgreSQL + PostGIS)
DATABASE_URL=postgresql://user:pass@localhost/vaigai_sense

# Cache & Message Queue
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1

# Model
MODEL_PATH=./models/drainage_gnn_model.pt
FORECAST_HORIZON=24

# Risk Thresholds
RISK_THRESHOLDS = {
  "low": 0.3,
  "medium": 0.5,
  "high": 0.7,
  "critical": 0.85
}

# Notifications
ALERT_CHANNELS=["email", "sms", "webhook"]
```

## Monitoring & Logging

### Health Checks

```bash
GET /health - API health status
```

### Logs

- Console: JSON-formatted structured logs
- File: `app.log` with rotation
- Supported levels: DEBUG, INFO, WARNING, ERROR

### Metrics

- Predictions generated per hour
- Alert accuracy (true positives, false positives)
- API latency and throughput
- Model confidence distribution

## Testing

```bash
# Run unit tests
pytest tests/ -v

# Run specific test
pytest tests/test_api.py::test_health_check -v

# With coverage
pytest tests/ --cov=app --cov-report=html
```

## Deployment

### Production Checklist

- [ ] Change `SECRET_KEY` to strong random string
- [ ] Set up SSL/TLS certificates
- [ ] Configure database backups
- [ ] Set weather API key in environment
- [ ] Test email/SMS notification services
- [ ] Set up monitoring and alerts
- [ ] Configure rate limiting
- [ ] Enable CORS for frontend domain only
- [ ] Run data quality validation script

### Scaling

1. **Horizontal**: Run multiple FastAPI instances behind load balancer
2. **Workers**: Scale Celery workers based on task queue depth
3. **Database**: Enable read replicas for analytics queries
4. **Cache**: Increase Redis memory or use external cache service

## Troubleshooting

### Database Connection Failed

```bash
# Check PostgreSQL is running
psql -U vaigai_user -d vaigai_sense -c "SELECT 1"

# Verify PostGIS extension
psql -U vaigai_user -d vaigai_sense -c "SELECT PostGIS_Version()"
```

### Redis Connection Issues

```bash
# Check Redis is running
redis-cli ping

# Clear cache if needed
redis-cli FLUSHALL
```

### Celery Tasks Not Running

```bash
# Check worker status
celery -A app.workers.tasks inspect active

# View task logs
celery -A app.workers.tasks events
```

## API Usage Examples

### 1. Register & Login

```bash
# Register
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "operator@vaigai.local",
    "username": "operator",
    "password": "secure_password",
    "full_name": "Sanitation Operator"
  }'

# Login
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "operator",
    "password": "secure_password"
  }'

# Get access token from response
TOKEN="eyJhbGc..."
```

### 2. Get City Forecast

```bash
curl -X GET http://localhost:8000/api/predictions/forecast/city \
  -H "Authorization: Bearer $TOKEN"
```

### 3. Get Node Forecast

```bash
curl -X GET http://localhost:8000/api/predictions/forecast/node/node_001 \
  -H "Authorization: Bearer $TOKEN"
```

### 4. List Active Alerts

```bash
curl -X GET http://localhost:8000/api/alerts/ \
  -H "Authorization: Bearer $TOKEN"
```

### 5. Acknowledge Alert

```bash
curl -X PATCH http://localhost:8000/api/alerts/alert_123/acknowledge \
  -H "Authorization: Bearer $TOKEN"
```

## Performance Targets

- **API Latency**: <500ms for most endpoints
- **Inference Time**: <5 min for full city (1000 nodes)
- **Alert Delivery**: <2 min from prediction to notification
- **Data Freshness**: Hourly forecast updates
- **Availability**: 99.5% uptime

## Future Enhancements

1. **Multi-step forecasting**: Uncertainty quantification for longer horizons
2. **Active learning**: Auto-label high-uncertainty predictions
3. **Transfer learning**: Pre-train on other cities' networks
4. **Real-time sensor integration**: IoT depth/flow measurements
5. **Automated desilting scheduling**: Optimization for efficiency
6. **Mobile app**: Field team access without browser

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
- [PyTorch Geometric](https://pytorch-geometric.readthedocs.io/)
- [Celery Documentation](https://docs.celeryproject.org/)
- [PostGIS Manual](https://postgis.net/documentation/)

## Support

For issues and questions:
1. Check logs: `docker-compose logs -f backend`
2. Review API docs: `http://localhost:8000/docs`
3. Check database schema: `psql -U vaigai_user -d vaigai_sense -c "\\dt"`

---

**Last Updated**: February 2026
**Version**: 2.0.0
