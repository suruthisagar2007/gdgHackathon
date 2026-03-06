# Quick Start Guide - Vaigai-Sense Backend

## 5-Minute Setup (Docker)

```bash
cd backend

# 1. Create environment file
cp .env.example .env

# 2. Start all services
docker-compose up -d

# 3. Check if services are ready (wait ~30 sec)
docker-compose logs -f backend

# 4. Access API
# - API: http://localhost:8000
# - Docs: http://localhost:8000/docs
# - Database: localhost:5432
# - Redis: localhost:6379
```

## Manual Setup (Without Docker)

```bash
# 1. Install PostgreSQL 13+ with PostGIS
# On Ubuntu:
sudo apt install postgresql postgresql-contrib postgis

# On macOS:
brew install postgresql postgis

# 2. Create database
createdb vaigai_sense
psql -d vaigai_sense -c "CREATE EXTENSION postgis"

# 3. Install dependencies
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 4. Setup database
python setup.py

# 5. Start Redis
redis-server

# 6. Run in separate terminals:

# Terminal 1: Backend API
uvicorn app.main:app --reload

# Terminal 2: Celery Worker
celery -A app.workers.tasks worker

# Terminal 3: Celery Beat (Scheduler)
celery -A app.workers.tasks beat
```

## API Usage

### 1. Register User

```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@madurai.gov.in",
    "username": "admin",
    "password": "admin123",
    "full_name": "Administrator"
  }'
```

### 2. Login

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin",
    "password": "admin123"
  }'

# Copy the access_token from response
TOKEN="your_token_here"
```

### 3. Run Forecast

```bash
curl -X POST http://localhost:8000/api/predictions/forecast/city \
  -H "Authorization: Bearer $TOKEN"
```

### 4. Get City Summary

```bash
curl -X GET http://localhost:8000/api/predictions/forecast/city \
  -H "Authorization: Bearer $TOKEN"
```

### 5. Get Node Forecast

```bash
curl -X GET http://localhost:8000/api/predictions/forecast/node/node_001 \
  -H "Authorization: Bearer $TOKEN"
```

### 6. List Alerts

```bash
curl -X GET http://localhost:8000/api/alerts/ \
  -H "Authorization: Bearer $TOKEN"
```

## API Documentation

After starting the backend, open:
- **Interactive API Docs**: http://localhost:8000/docs
- **ReDoc Documentation**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## Database

### Access PostgreSQL

```bash
# Using psql
psql -U vaigai_user -d vaigai_sense

# List tables
\dt

# Query nodes
SELECT id, name, node_type, latitude, longitude FROM nodes LIMIT 5;

# Query predictions
SELECT node_id, forecast_time, overflow_probability, risk_level 
FROM predictions LIMIT 10;
```

### View Redis Cache

```bash
# Connect to Redis
redis-cli

# List all keys
KEYS *

# Get value
GET key_name

# Clear cache
FLUSHDB
```

## Key Directories

```
backend/
├── app/
│   ├── api/              # REST API endpoints
│   ├── core/             # Configuration, database, security
│   ├── data/             # Data ingestion, graph building
│   ├── ml/               # GNN model, feature engineering
│   ├── models/           # SQLAlchemy ORM models
│   ├── schemas/          # Pydantic request/response schemas
│   ├── services/         # Business logic (predictions, alerts, weather)
│   ├── workers/          # Celery async tasks
│   └── main.py           # FastAPI app initialization
├── tests/                # Unit & integration tests
├── models/               # Saved GNN model weights
├── requirements.txt      # Python dependencies
├── docker-compose.yml    # Docker services
└── README.md             # Full documentation
```

## Common Tasks

### Add New Nodes to System

```python
from app.data.ingester import DataIngester
from app.core.database import SessionLocal

db = SessionLocal()
ingester = DataIngester()

# From GeoJSON
nodes_data = ingester.load_geojson('data/new_drainage_network.geojson')
ingester.ingest_nodes(db, nodes_data)

db.close()
```

### Manual Forecast Trigger

```python
from app.services.prediction import PredictionService
from app.core.database import SessionLocal

db = SessionLocal()
predictor = PredictionService(db)
result = predictor.run_citywide_forecast()
print(result)
db.close()
```

### Check Model Status

```python
from app.ml.model import ModelManager

manager = ModelManager()
manager.load_model(input_dim=32)
info = manager.get_model_info()
print(info)
```

### Run Tests

```bash
pytest tests/ -v
pytest tests/test_api.py::test_health_check -v
pytest tests/ --cov=app
```

## Troubleshooting

### Port Already in Use

```bash
# Find and kill process using port 8000
lsof -i :8000
kill -9 <PID>
```

### Database Connection Error

```bash
# Check PostgreSQL is running
sudo systemctl status postgresql

# Or on macOS
brew services list | grep postgres

# Reset connections
psql -U vaigai_user -d vaigai_sense -c "SELECT 1"
```

### Celery Tasks Not Processing

```bash
# Check worker is running
celery -A app.workers.tasks inspect active

# View pending tasks
celery -A app.workers.tasks inspect reserved

# Purge tasks if stuck
celery -A app.workers.tasks purge
```

### Memory Issues

```bash
# Check Redis memory
redis-cli INFO memory

# Clear expired keys
redis-cli EVICT

# Restart services
docker-compose restart
```

## Next Steps

1. ✅ **Backend running** - API accessible at http://localhost:8000
2. 📊 **Load your data** - Import GIS shapefiles/GeoJSON
3. 🧠 **Train GNN model** - Use historical incidents as labels
4. 🔔 **Configure alerts** - Set up email/SMS notification credentials
5. 🎨 **Connect frontend** - Frontend team integrates with backend API
6. 🧪 **Test predictions** - Validate against known hotspots (Sellur, etc.)
7. 📈 **Monitor performance** - Track accuracy and system metrics

## Additional Resources

- [API Reference](./README.md)
- [Database Schema](./app/models/models.py)
- [Feature Engineering](./app/ml/features.py)
- [ML Model](./app/ml/model.py)

---

**Questions?** Check the full [Backend README](./README.md)
