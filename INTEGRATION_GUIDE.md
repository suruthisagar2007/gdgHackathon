# 🚀 Vaigai-Sense Integration Testing Guide

## Quick Start (5 minutes)

### 1️⃣ Start Backend
```bash
cd backend
docker-compose up -d
```

Wait ~30 seconds for services to start.

**Verify Backend:**
```bash
curl http://localhost:8000/health
# Should return: {"status":"healthy", ...}
```

### 2️⃣ Start Frontend
```bash
cd frontend
npm install  # if first time
npm run dev
```

### 3️⃣ Test Integration
Open browser: **http://localhost:5173**

**Demo Credentials:**
- Username: `admin`
- Password: `admin123`

---

## What Gets Tested

### ✅ Frontend Connects to Backend
- Authentication: Login redirects to dashboard
- API calls: Fetches forecast data
- Real-time: Updates every 60 seconds
- Alerts: Shows active drainage alerts

### ✅ Data Flow
```
Frontend           Backend            Database
  ┌─────┐            ┌─────┐            ┌─────┐
  │Login│───POST────>│Auth │───Query───>│User │
  └─────┘            └─────┘            └─────┘
           ◄─JWT token─

  ┌────────┐         ┌──────────┐       ┌───────┐
  │Forecast├─GET────>│Prediction├──SQL─>│Predict│
  └────────┘         └──────────┘       └───────┘
           ◄─JSON data─

  ┌──────┐           ┌──────┐           ┌──────┐
  │Alerts├─GET────────>│Alerts├──SQL────>│Alerts│
  └──────┘           └──────┘           └──────┘
           ◄─JSON data─
```

---

## Troubleshooting

### Frontend shows "Server Error"

**Cause:** Backend not responding
```bash
# Check backend is running
curl http://localhost:8000/health

# If not running:
cd backend
docker-compose up -d
docker-compose logs -f backend
```

### Login fails

**Cause:** User not created yet
```bash
# Create demo user via API:
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email":"admin@test.com",
    "username":"admin",
    "password":"admin123",
    "full_name":"Admin User"
  }'
```

### Dashboard shows no data

**Cause:** No forecast data generated
```bash
# Trigger forecast manually:
curl -X POST http://localhost:8000/api/predictions/forecast/city \
  -H "Authorization: Bearer <TOKEN>"

# Get city forecast:
curl http://localhost:8000/api/predictions/forecast/city \
  -H "Authorization: Bearer <TOKEN>"
```

### CORS errors in browser console

**Check:** Frontend .env.local is correct
```env
VITE_API_URL=http://localhost:8000
```

### Port already in use

```bash
# Frontend: 5173
# Kill process on port 5173
lsof -i :5173  # Find PID
kill -9 <PID>

# Backend: 8000
lsof -i :8000
kill -9 <PID>
```

---

## Manual API Testing

### 1. Register User
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email":"test@test.com",
    "username":"testuser",
    "password":"test123",
    "full_name":"Test User"
  }'
```

### 2. Login
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username":"testuser",
    "password":"test123"
  }'

# Response contains access_token - copy it
```

### 3. Get Current User
```bash
TOKEN="<paste_token_here>"
curl http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer $TOKEN"
```

### 4. Get City Forecast
```bash
curl http://localhost:8000/api/predictions/forecast/city \
  -H "Authorization: Bearer $TOKEN"
```

### 5. Get Active Alerts
```bash
curl http://localhost:8000/api/alerts/ \
  -H "Authorization: Bearer $TOKEN"
```

### 6. Get Drainage Nodes
```bash
curl http://localhost:8000/api/nodes/ \
  -H "Authorization: Bearer $TOKEN"
```

---

## System Status Checks

### Backend Components
```bash
# Backend API
curl http://localhost:8000/health

# Database (via API)
curl http://localhost:8000/api/nodes/ \
  -H "Authorization: Bearer <TOKEN>"

# Redis (via container)
docker exec vaigai_redis redis-cli ping
# Should return: PONG

# Celery Workers (via container)
docker exec vaigai_celery_worker celery inspect active
```

### Frontend Build Check
```bash
cd frontend
npm run build
# Check dist/ folder created, no errors

npm run preview
# Open http://localhost:4173
```

---

## Performance Baseline

**Expected response times:**
- Login: <500ms
- City Forecast: <1s
- Alerts List: <500ms
- Node List: <500ms

**Expected throughput:**
- 60+ requests/second (with multiple frontend instances)

**Uptime:**
- Backend: 99.5%+
- Frontend: 100% (static files)

---

## Full Integration Test Scenario

**Estimated time: 10 minutes**

### Setup (2 min)
```bash
# Terminal 1: Backend
cd backend && docker-compose up -d && sleep 10

# Terminal 2: Frontend
cd frontend && npm run dev
```

### Test (8 min)

1. **Open Frontend** (1 min)
   - [ ] Browser opens http://localhost:5173
   - [ ] Login page displays
   - [ ] Styling loads (no layout issues)

2. **Authentication** (2 min)
   - [ ] Login with admin/admin123
   - [ ] Dashboard loads
   - [ ] User avatar shows in header
   - [ ] Token saved in localStorage

3. **Dashboard Data** (3 min)
   - [ ] Stats cards show numbers (not 0)
   - [ ] Alerts list populates
   - [ ] Weather info displays
   - [ ] No error messages

4. **Refresh & Interaction** (2 min)
   - [ ] Page refresh keeps user logged in
   - [ ] Manual forecast refresh works
   - [ ] Click alert links (ready for map)
   - [ ] Logout button works

### Results
- ✅ All checks pass = Integration successful
- ⚠️  Some warnings = Minor issues to fix
- ❌ Multiple failures = Connection problem

---

## Docker Container Status

```bash
# View all running containers
docker ps

# Expected output:
# vaigai_postgres - PostgreSQL database
# vaigai_redis - Redis cache  
# vaigai_backend - FastAPI application
# vaigai_celery_worker - Background jobs
# vaigai_celery_beat - Task scheduler

# View logs
docker-compose logs -f backend    # Backend API logs
docker-compose logs -f postgres   # Database logs
docker compose logs -f redis      # Cache logs
docker-compose logs -f celery_worker  # Worker logs

# Stop all
docker-compose down

# Stop and remove data
docker-compose down -v
```

---

## Browser DevTools Inspection

### Network Tab
- Monitor XHR/Fetch requests to backend
- Check response times
- Verify auth tokens in headers

### Console Tab
- Check for JavaScript errors
- Look for API error messages
- Verify console logs from code

### Application Tab → LocalStorage
- Should see: `access_token`
- Should NOT see: Passwords, sensitive data

### Application Tab → Network
- Check API calls are going to http://localhost:8000
- Verify CORS headers present

---

## Next Integration Steps

After successful testing:

1. **Map Integration**
   ```bash
   npm install leaflet geojson
   # Update Dashboard.tsx to show live GeoJSON
   ```

2. **Real-time Alerts**
   ```
   Add WebSocket listener for live updates
   ```

3. **Desilting Roadmap UI**
   ```
   Create maintenance planning component
   ```

4. **Production Build**
   ```bash
   npm run build
   npm run preview  # test production build locally
   ```

---

**Last Updated**: February 2026  
**Status**: 🟢 Ready for Full Integration Test
