# 🚀 Vaigai-Sense Startup Guide (XAMPP + Local Services)

## ✅ System Status

| Component | Status | Details |
|-----------|--------|---------|
| **MySQL** | ✅ Running (XAMPP) | Port 3306, Database: vaigai_sense |
| **Python** | ✅ Installed | Version 3.14 |
| **Node.js** | ✅ Installed | Version 24.11.1 |
| **Docker** | ⚠️ Not Running | Need to start Docker Desktop |
| **Backend Deps** | 🔄 Installing | pip install running |

---

## 📋 Startup Steps (5 minutes)

### Step 1: Start Docker Desktop ⚡

1. **Open** `C:\Program Files\Docker\Docker\Docker Desktop.exe`
2. **Wait** for tray icon to appear (2-3 minutes first time)
3. Verify: Run in PowerShell
   ```powershell
   docker ps
   # Should show: CONTAINER ID    IMAGE     COMMAND     CREATED     STATUS
   ```

### Step 2: Start Redis (Docker)

Open PowerShell in project root:
```powershell
cd d:\Hackathon\Tessa_v2.0_HackathON\backend
docker-compose up -d redis
```

**Verify Redis started:**
```powershell
docker ps --filter "name=redis"
# Should show: vaigai_redis running
```

### Step 3: Wait for Backend Dependencies

```powershell
# Check if still installing
cd d:\Hackathon\Tessa_v2.0_HackathON\backend
pip list | Select-String "fastapi|celery|torch"
# Should show installed packages
```

If not done yet, wait 1-2 minutes and check again.

### Step 4: Start Backend API

**Open Terminal 1:**
```powershell
cd d:\Hackathon\Tessa_v2.0_HackathON\backend
python setup.py
# Creates tables in MySQL database

# Wait ~5 seconds, then:
uvicorn app.main:app --reload --port 8000
```

**Expected output:**
```
INFO:     Uvicorn running on http://127.0.0.1:8000
INFO:     Application startup complete
```

### Step 5: Start Frontend

**Open Terminal 2:**
```powershell
cd d:\Hackathon\Tessa_v2.0_HackathON\frontend

# First time only:
npm install

# Then start dev server:
npm run dev
```

**Expected output:**
```
VITE v7.x.x  ready in xxx ms

➜  Local:   http://localhost:5173/
```

### Step 6: Test in Browser

1. Open: **http://localhost:5173**
2. See login page with "Demo Credentials" section
3. Login with:
   - **Username:** `admin`
   - **Password:** `admin123`
4. Click **Sign In**
5. Should see dashboard with prediction stats

---

## 🔍 Verification Checklist

After all services running:

- [ ] Redis container running: `docker ps | Select-String redis`
- [ ] MySQL connection: `& "C:\xampp\mysql\bin\mysql" -u root -e "SELECT 1"`
- [ ] Backend API: `curl http://localhost:8000/health`
- [ ] Frontend loaded: http://localhost:5173
- [ ] Dashboard displays data after login

---

## 📊 Service Status Commands

### Check Services Running

```powershell
# MySQL (XAMPP)
& "C:\xampp\mysql\bin\mysql" -u root -e "SELECT 'MySQL OK'"

# Redis (Docker)
docker ps --filter "name=redis"

# Backend API
curl http://localhost:8000/health

# Frontend
curl http://localhost:5173
```

### View Logs

```powershell
# Backend logs (running terminal shows them live)

# Redis logs
docker-compose logs -f redis

# MySQL logs (in XAMPP control panel)
```

---

## 🔐 MySQL Helper Script

A helper script was created at: `mysql.bat`

**Usage:**
```powershell
# Show all databases
.\mysql.bat -e "SHOW DATABASES;"

# Connect to Vaigai-Sense database
.\mysql.bat vaigai_sense

# Run SQL query
.\mysql.bat vaigai_sense -e "SHOW TABLES;"
```

---

## ⚠️ Common Issues

### ❌ "Connection refused" on backend startup

**Problem:** MySQL not running

**Solution:**
```powershell
# Make sure XAMPP MySQL is running via XAMPP Control Panel
# If not, start it and wait 5 seconds before starting backend
```

### ❌ "Docker command not found"

**Problem:** Docker Desktop not running

**Solution:**
```powershell
# Start Docker Desktop application
# Or use XAMPP's bundled MySQL instead (no Redis needed for basic testing)
```

### ❌ "Redis connection refused"

**Problem:** Redis container not started or Docker not ready

**Solution:**
```powershell
# Check Docker is running
docker ps

# Check Redis startup
docker-compose logs redis

# Restart Redis
docker-compose down redis
docker-compose up -d redis
```

### ❌ "npm: The term 'npm' is not recognized"

**Problem:** Node.js not in PATH

**Solution:**
```powershell
# Close PowerShell, reopen it
npm --version
# Should work now
```

### ❌ "Database tables not found"

**Problem:** `setup.py` didn't run or failed

**Solution:**
```powershell
cd backend
python setup.py
# Check for errors

# Verify tables created
& "C:\xampp\mysql\bin\mysql" -u root vaigai_sense -e "SHOW TABLES;"
```

---

## 🎯 Service Endpoints

| Service | URL | Status |
|---------|-----|--------|
| **Frontend** | http://localhost:5173 | Main UI |
| **Backend API** | http://localhost:8000 | REST endpoints |
| **API Docs** | http://localhost:8000/docs | Swagger UI |
| **MySQL** | localhost:3306 | XAMPP service |
| **Redis** | localhost:6379 | Docker container |

---

## 🧪 Quick Test Script

Save as `test.ps1` and run: `.\test.ps1`

```powershell
Write-Host "Testing Vaigai-Sense Services..."
Write-Host ""

# Test MySQL
Write-Host "1. MySQL..."
$mysql_result = & "C:\xampp\mysql\bin\mysql" -u root -e "SELECT 1" 2>&1
if ($mysql_result -match "1") { Write-Host "   ✅ MySQL OK" } else { Write-Host "   ❌ MySQL FAILED" }

# Test Redis
Write-Host "2. Redis..."
$redis_result = docker ps --filter "name=redis" --format "{{.Status}}" 2>&1
if ($redis_result -match "Up") { Write-Host "   ✅ Redis OK" } else { Write-Host "   ❌ Redis Not Running" }

# Test Backend
Write-Host "3. Backend API..."
$api_result = curl -s http://localhost:8000/health 2>&1
if ($api_result -match "healthy") { Write-Host "   ✅ Backend OK" } else { Write-Host "   ❌ Backend Not Responding" }

# Test Frontend
Write-Host "4. Frontend..."
$frontend_result = curl -s -o /dev/null -w "%{http_code}" http://localhost:5173 2>&1
if ($frontend_result -eq "200") { Write-Host "   ✅ Frontend OK" } else { Write-Host "   ❌ Frontend Not Running (Code: $frontend_result)" }

Write-Host ""
Write-Host "Test Complete!"
```

---

## 🚀 Next: Test End-to-End Flow

1. **Backend Running?** → Check `http://localhost:8000/docs`
2. **Frontend Loaded?** → See login page at `http://localhost:5173`
3. **Login Works?** → Dashboard should load with data
4. **Real Data Showing?** → Stats cards show numbers (not 0)

---

## 📚 Project Structure

```
Tessa_v2.0_HackathON/
├── backend/
│   ├── app/
│   │   ├── core/          # Config, database, security
│   │   ├── models/        # SQLAlchemy ORM
│   │   ├── api/           # Route handlers
│   │   ├── services/      # Business logic
│   │   └── workers/       # Celery tasks
│   ├── requirements.txt
│   ├── setup.py           # Database init
│   └── docker-compose.yml
├── frontend/
│   ├── src/
│   │   ├── pages/         # Dashboard, LoginPage
│   │   ├── services/      # API client
│   │   ├── context/       # Auth provider
│   │   └── hooks/         # Real-time data hooks
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

---

## ⏹️ Stopping Services

### Stop Backend
```powershell
# In backend terminal: Press Ctrl+C
```

### Stop Frontend
```powershell
# In frontend terminal: Press Ctrl+C
```

### Stop Redis
```powershell
docker-compose down redis
```

### Stop All Services
```powershell
docker-compose down
```

---

**Now Follow the Startup Steps Above! 🎉**
