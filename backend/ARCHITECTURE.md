# Backend Architecture

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                       Frontend (React/Vue)                       │
│                    (Handled by other team)                       │
└─────────────────┬───────────────────────────────────────────────┘
                  │ HTTPS
┌─────────────────▼───────────────────────────────────────────────┐
│                   FastAPI Backend (Python)                       │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │        REST API Layer (Controllers)                      │    │
│  │  - /api/predictions/* - Forecast management             │    │
│  │  - /api/alerts/*      - Alert operations                │    │
│  │  - /api/nodes/*       - Network topology                │    │
│  │  - /api/auth/*        - Authentication                  │    │
│  └──────┬────────────────────────────────────────────────┬─┘    │
│         │                                                │       │
│  ┌──────▼─────────────────────────────────────────────┬─▼──┐    │
│  │         Service Layer (Business Logic)             │    │    │
│  │  - PredictionService  - Forecast inference         │    │    │
│  │  - AlertService       - Risk notifications         │    │    │
│  │  - WeatherService     - API data fetching          │    │    │
│  │  - NotificationService- Multi-channel delivery     │    │    │
│  └──────┬───────────────────────────────────────────┬─▼──┘    │
│         │                                           │         │
│  ┌──────▼──────────────┐              ┌────────────▼──────┐   │
│  │   Data Layer        │              │   ML Layer        │   │
│  │  - DataIngester     │              │  - ModelManager   │   │
│  │  - GraphBuilder     │              │  - FeatureEngineer│   │
│  │  - GraphValidator   │              │  - DrainageGNNModel│  │
│  └──────┬──────────────┘              └────────────┬──────┘   │
│         │                                          │         │
└─────────┼──────────────────────────────────────────┼─────────┘
          │                                          │
┌─────────▼──────────────────────────────────────────▼─────────┐
│                    Core Dependencies                          │
│  - PostgreSQL + PostGIS (Geospatial DB)                      │
│  - Redis (Cache & Message Queue)                             │
│  - PyTorch + PyTorch Geometric (GNN)                          │
│  - Celery + Beat (Async Tasks & Scheduling)                  │
│  - SQLAlchemy (ORM)                                           │
└──────────────────────────────────────────────────────────────┘
```

## Data Flow

### Prediction Pipeline

```
1. SCHEDULED TASK (Hourly)
   Celery Beat → run_prediction_forecast()
   
2. DATA GATHERING
   Weather Service → Fetch OpenWeatherMap API
   Graph Builder → Load from PostgreSQL
   Feature Engineer → Extract node/edge/rainfall/temporal features
   
3. MODEL INFERENCE
   GNN Model → 24-step forward pass (torch_geometric)
   Output: overflow_probability per node (0-1)
   
4. RISK ASSESSMENT
   AlertService.determine_risk_level(probability)
   → Low / Medium / High / Critical
   
5. ALERT TRIGGERING
   if probability > 0.5 and no_recent_alert(node_id):
   → Create Alert record
   → Trigger Celery task: trigger_alerts()
   
6. NOTIFICATION
   NotificationService.send_alert_notification()
   → Email, SMS, Webhook channels
   
7. PERSISTENCE
   Store Prediction records in PostgreSQL
   Cache results in Redis (TTL: 1 hour)
```

### User Request Flow

```
Frontend Request
   │
   ▼
FastAPI Router (api/*)
   │
   ▼
Dependency Injection (get_db, get_current_user)
   │
   ▼
Service Layer (Business Logic)
   │
   ├─→ Query Database (SQLAlchemy)
   ├─→ Cache Check (Redis)
   ├─→ Compute Features
   └─→ Generate Response
   │
   ▼
Pydantic Schema Validation & Serialization
   │
   ▼
JSON Response
   │
   ▼
Frontend Display
```

## Component Interactions

### FastAPI + SQLAlchemy + PostgreSQL

```python
# Request arrives
GET /api/nodes/?ward=Sellur

  ↓ Route Handler ↓

async def list_nodes(ward, db: Session):
  query = db.query(Node).filter(Node.ward == ward)
  nodes = query.all()
  return nodes

  ↓ SQLAlchemy ↓

SELECT * FROM nodes WHERE ward = 'Sellur'

  ↓ PostgreSQL ↓

│ id      │ name    │ node_type │ latitude │ longitude │
├─────────┼─────────┼───────────┼──────────┼───────────┤
│ node_001│ Sellur  │ junction  │ 9.94     │ 77.73     │
│ node_002│ Sellur  │ manhole   │ 9.945    │ 77.735    │
└─────────┴─────────┴───────────┴──────────┴───────────┘
```

### GNN Inference Pipeline

```
Graph Topology              Features
    │                          │
    ├─→┌─────────────────────┐│
       │   Graph Constructor  │┤
       │   (PyTorch Geometric)││
       └──────────┬─────────┬─┘
                  │         │
                  ▼         ▼
           Edge Index    Node Features
           (COO format)   (Tensor)
                  │         │
                  └────┬────┘
                       │
                       ▼
            ┌──────────────────────┐
            │ GAT Layer 1 (4-head) │
            │ x = σ(attention(x))  │
            └──────────┬───────────┘
                       │
            ┌──────────▼───────────┐
            │ GAT Layer 2 (4-head) │
            └──────────┬───────────┘
                       │
            ┌──────────▼───────────┐
            │ GAT Layer 3 (1-head) │
            └──────────┬───────────┘
                       │
            ┌──────────▼───────────┐
            │ LSTM (temporal seq)  │
            │ 24-step forecasting  │
            └──────────┬───────────┘
                       │
            ┌──────────▼───────────┐
            │ Output Layer (Sigmoid)
            │ [0-1] probability    │
            └──────────────────────┘
```

### Celery Task Scheduling

```
Celery Beat (Scheduler)
    │
    ├─ 00:00, 01:00, 02:00... (Hourly)
    │
    ▼
Celery Worker Pool (Redis Queue)
    │
    ├─→ fetch_weather_data()
    │   └─→ WeatherService.fetch_current_weather()
    │       └─→ Store in PostgreSQL + Redis
    │
    ├─→ run_prediction_forecast()
    │   └─→ PredictionService.run_citywide_forecast()
    │       └─→ GNN inference on all nodes
    │       └─→ Store Predictions
    │
    ├─→ trigger_alerts()
    │   └─→ AlertService.should_trigger_alert()
    │       └─→ Create Alert + Notify
    │
    └─→ cleanup_old_data()
        └─→ Archive old predictions/weather
```

## Database Schema

### Key Tables

```
nodes
  id (PK)
  node_type (junction|manhole|pumping_station|outfall|treatment_plant)
  geometry (PostGIS POINT - indexed for spatial queries)
  latitude, longitude
  diameter_mm, depth_m, capacity_lps
  historical_overflow_count
  centrality_score, is_bottleneck
  last_desilting_date

edges
  id (PK)
  source_node_id (FK → nodes.id)
  target_node_id (FK → nodes.id)
  geometry (PostGIS LINESTRING)
  length_m, diameter_mm, capacity_lps
  historical_blockage_count
  is_critical

predictions
  id (PK)
  node_id (FK → nodes.id)
  prediction_time, forecast_time, hours_ahead
  overflow_probability (0.0-1.0)
  risk_level (low|medium|high|critical)
  confidence
  contributing_features (JSON)

alerts
  id (PK)
  node_id (FK → nodes.id, nullable)
  alert_type (overflow_risk|threshold_breach|model_drift)
  severity (low|medium|high|critical)
  triggered_at, expected_event_time
  acknowledged_at, resolved_at
  channels_sent (JSON array)

incidents
  id (PK)
  node_id (FK → nodes.id)
  incident_type (overflow|blockage|backup)
  severity, incident_start, incident_end
  was_predicted, prediction_leads_hours
  root_cause, resolution_action

weather_data
  id (PK)
  latitude, longitude
  observation_time
  rainfall_mm, humidity_percent, temperature_celsius
  rainfall_intensity_mmph, pressure_hpa
  weather_alert (heavy_rain|thunderstorm)
  data_source (openweathermap|imd|local_station)
  is_forecast (boolean)
```

## Authentication & Authorization

```
User Registration
    │
    ▼
Hash Password (bcrypt)
    │
    ▼
Store in DB with roles
    │
    ▼
User Login
    │
    ├─→ Verify password
    └─→ Generate JWT token (HS256)
        {sub: user_id, roles: [user|operator|analyst|admin]}
    │
    ▼
Frontend stores token in localStorage
    │
    ▼
Every API request includes token in header:
Authorization: Bearer <JWT_TOKEN>
    │
    ▼
FastAPI dependency (get_current_user)
    │
    ├─→ Extract token from header
    ├─→ Verify signature
    ├─→ Check expiration
    └─→ Return user info or raise 401
    │
    ▼
Route handler receives authenticated user
```

## Deployment Architecture

### Production Layout

```
                            ┌──────────────────┐
                            │  Nginx/Traefik   │
                            │ (Load Balancer)  │
                            └────────┬─────────┘
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        │                            │                            │
        ▼                            ▼                            ▼
    ┌────────┐                  ┌────────┐                  ┌────────┐
    │ API 1  │                  │ API 2  │                  │ API 3  │
    │(Uvicorn)                  │(Uvicorn)                  │(Uvicorn)
    └────┬───┘                  └────┬───┘                  └────┬───┘
         │                           │                          │
         └───────────────────┬───────┴──────────────────────────┘
                             │
                ┌────────────┼────────────┐
                │            │            │
                ▼            ▼            ▼
         ┌──────────┐  ┌──────────┐ ┌──────────┐
         │ Worker 1 │  │ Worker 2 │ │ Worker 3 │
         │(Celery)  │  │(Celery)  │ │(Celery)  │
         └──────────┘  └──────────┘ └──────────┘
                       │            │
                       └────┬───────┘
                            │
         ┌──────────────────┴──────────────────┐
         │                                     │
         ▼                                     ▼
    ┌──────────┐                        ┌────────────┐
    │  Redis   │◄───Message Queue───────┤ PostgreSQL │
    │  Cache   │                        │  + PostGIS │
    └──────────┘                        └────────────┘
         ▲                                     ▲
         └─────────Data Persistence───────────┘
```

---

**Diagram Legend**: → = data flow, | = network connection, ◄► = bidirectional
