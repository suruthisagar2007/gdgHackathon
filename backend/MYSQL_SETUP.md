# MySQL Setup for Vaigai-Sense

## 🗄️ Why MySQL Instead of PostgreSQL?

| Aspect | PostgreSQL + Docker | MySQL Local |
|--------|-------------------|-------------|
| **Setup** | Automatic (Docker) | Manual, but no containers |
| **PostGIS** | ✅ Full spatial indexing | ❌ Limited spatial support |
| **Performance** | Better for complex queries | Simpler queries, faster setup |
| **Storage** | Docker volume | Local MySQL datadir |
| **Your Preference** | - | ✅ You chose this |

**Note:** Spatial queries will use lat/lng distance calculations instead of postGIS.

---

## 📋 Prerequisites

### Windows

1. **Download MySQL 8.0**
   - Visit: https://dev.mysql.com/downloads/mysql/
   - Download: MySQL Community Server 8.0.x (Windows)
   - Choose: MSI Installer

2. **Install MySQL**
   - Run the installer
   - **Server Port:** 3306 (default)
   - **Root Password:** `root`
   - **Character Set:** UTF8MB4
   - Start service: "MySQL80" should be running

3. **Verify Installation**
   ```bash
   mysql --version
   # Output: mysql  Ver 8.0.x
   ```

### macOS (Homebrew)

```bash
brew install mysql
brew services start mysql
mysql_secure_installation

# Set root password to: root
# For other prompts, press Enter to accept defaults
```

### Linux (Ubuntu/Debian)

```bash
sudo apt-get install mysql-server
sudo mysql_secure_installation

# Login and set password:
sudo mysql -u root
ALTER USER 'root'@'localhost' IDENTIFIED BY 'root';
FLUSH PRIVILEGES;
```

---

## 🚀 Quick Start (5 minutes)

### 1️⃣ Create Database

```bash
mysql -u root -p

# Paste this (then press Enter):
# Password: root
```

Then in MySQL prompt:
```sql
CREATE DATABASE vaigai_sense CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE vaigai_sense;

-- Create indexes for performance
CREATE INDEX idx_nodes_lat_lng ON nodes(latitude, longitude);
CREATE INDEX idx_nodes_type ON nodes(node_type);
CREATE INDEX idx_edges_source_target ON edges(source_node_id, target_node_id);
```

### 2️⃣ Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 3️⃣ Start Services

**Terminal 1 - Start Redis (Docker):**
```bash
cd backend
docker-compose up -d redis
```

**Terminal 2 - Start Backend:**
```bash
cd backend
python setup.py  # Initialize database
uvicorn app.main:app --reload --port 8000
```

**Terminal 3 - Start Frontend:**
```bash
cd frontend
npm run dev
```

If startup is slow (first time):
```bash
docker logs vaigai_redis  # Check Redis started
curl http://localhost:8000/health  # Check backend API
```

---

## 🔍 Verify Setup

### Check MySQL Connection

```bash
mysql -u root -p vaigai_sense

# Paste this SQL:
SHOW TABLES;

# Output should show:
# nodes, edges, predictions, alerts, incidents, weather_data, users, audit_logs
```

### Check Backend API

```bash
curl http://localhost:8000/api/auth/me \
  -H "Authorization: Bearer invalid"

# Should return error (expected - no token provided)
```

### Check Frontend

Open browser: http://localhost:5173
Should see login page with demo credentials shown

---

## 📊 Database Schema

### Tables Created

```
nodes (drainage junctions/manholes)
  - id, node_type, name, ward, street
  - latitude, longitude (instead of PostGIS POINT)
  - diameter_mm, depth_m, capacity_lps
  - desilting_frequency, maintenance dates
  
edges (pipe segments)
  - id, source_node_id, target_node_id
  - length_m, diameter_mm, slope_percent
  - capacity_lps, material, age_years
  
predictions (24h overflow forecasts)
  - id, node_id, predicted_probability
  - forecast_timestamp, confidence_score
  
alerts (drainage alerts)
  - id, node_id, severity, status
  - created_at, acknowledged_at, resolved_at
  
incidents (actual overflows recorded)
  - id, node_id, overflow_start, overflow_end
  
weather_data (rainfall & forecast)
  - id, location, rain_1h, rain_3h, rain_24h
  
users (system users)
  - id, username, email, hashed_password, role
  
audit_logs (system audit trail)
  - id, user_id, action, timestamp
```

### Spatial Queries (MySQL workaround)

**Instead of:**
```sql
-- PostGIS (not available)
SELECT * FROM nodes 
WHERE ST_DWithin(geometry, 'POINT(78.1 9.9)', 500)
```

**Use:**
```sql
-- MySQL distance formula
SELECT * FROM nodes 
WHERE (
  6371 * acos(cos(radians(9.9)) * cos(radians(latitude)) * 
  cos(radians(longitude) - radians(78.1)) + 
  sin(radians(9.9)) * sin(radians(latitude)))
) <= 0.5;  -- Distance in km
```

---

## 🛠️ Common Issues

### ❌ "Connection refused on port 3306"

**Problem:** MySQL not running

**Solution:**
```bash
# Windows (PowerShell as Admin)
Restart-Service MySQL80

# macOS
brew services restart mysql

# Linux (Ubuntu)
sudo systemctl start mysql
```

### ❌ "Access denied for user 'root'@'localhost'"

**Problem:** Wrong password

**Solution:**
```bash
# Reset MySQL password (Windows, run as Admin):
mysqld --skip-grant-tables

# In another terminal:
mysql -u root
FLUSH PRIVILEGES;
ALTER USER 'root'@'localhost' IDENTIFIED BY 'root';
EXIT;

# Restart MySQL
net stop MySQL80
net start MySQL80
```

### ❌ "No module named 'pymysql'"

**Problem:** Dependencies not installed

**Solution:**
```bash
cd backend
pip install PyMySQL

# Or reinstall all:
pip install -r requirements.txt
```

### ❌ "Backend says 'database connection failed'"

**Problem:** vaigai_sense database not created

**Solution:**
```bash
mysql -u root -p root -e "CREATE DATABASE vaigai_sense CHARACTER SET utf8mb4;"
python backend/setup.py
```

### ❌ "Unable to resolve host 'mysql'"

**Problem:** Docker trying to connect to MySQL (old config)

**Solution:**
This should be fixed now. Check `docker-compose.yml` for:
```yaml
DATABASE_URL: mysql+pymysql://root:root@host.docker.internal:3306/vaigai_sense
```

---

## 🔄 Backup & Restore

### Backup Database

```bash
mysqldump -u root -p vaigai_sense > backup.sql

# Compress
gzip backup.sql
```

### Restore from Backup

```bash
mysql -u root -p vaigai_sense < backup.sql
# Or:
gunzip < backup.sql.gz | mysql -u root -p vaigai_sense
```

---

## 📈 Performance Tuning (Optional)

### MySQL Configuration (my.ini / my.cnf)

```ini
[mysqld]
max_connections = 1000
innodb_buffer_pool_size = 1G
innodb_log_file_size = 256M
query_cache_size = 64M
query_cache_type = 1
```

### Check Performance

```bash
mysql -u root -p vaigai_sense

# Check table sizes
SELECT 
    TABLE_NAME,
    ROUND(((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024), 2) MB
FROM INFORMATION_SCHEMA.TABLES 
WHERE TABLE_SCHEMA = 'vaigai_sense'
ORDER BY (DATA_LENGTH + INDEX_LENGTH) DESC;

# Check connections
SHOW STATUS LIKE 'Threads%';
```

---

## 🔐 Security Notes

⚠️ **For Development Only:**
- Current password: `root` (change in production!)
- No authentication on MySQL port (3306)
- Change before deployment to production

**For Production:**
```bash
# Create application user with limited privileges
CREATE USER 'vaigai_app'@'localhost' IDENTIFIED BY 'strong_password_here';
GRANT SELECT, INSERT, UPDATE, DELETE ON vaigai_sense.* TO 'vaigai_app'@'localhost';
FLUSH PRIVILEGES;

# Update .env or docker-compose.yml
DATABASE_URL=mysql+pymysql://vaigai_app:strong_password_here@localhost:3306/vaigai_sense
```

---

## 🚩 Docker Integration

### Running Only Redis in Docker

Since MySQL is local, you only need Redis:

```bash
cd backend
docker-compose up -d redis

# Check Redis is running
docker ps | grep redis
```

### Backend Still Needs Docker?

If you want to Dockerize backend too (but use local MySQL):

```bash
docker-compose up -d backend celery_worker celery_beat
```

Services will connect to:
- MySQL: `host.docker.internal:3306` (Docker's way to reach host)
- Redis: `redis:6379` (Docker internal network)

---

## 📝 Configuration Files Updated

- ✅ `app/core/config.py` - MySQL connection string
- ✅ `app/core/database.py` - Removed PostGIS extension loading
- ✅ `app/models/models.py` - Removed Geometry types, kept lat/lng
- ✅ `requirements.txt` - Replaced psycopg2/geoalchemy2 with PyMySQL
- ✅ `docker-compose.yml` - Removed PostgreSQL service

---

## ✅ Startup Checklist

- [ ] MySQL installed and running
- [ ] Database `vaigai_sense` created
- [ ] Python dependencies installed (`pip install -r requirements.txt`)
- [ ] Redis running (`docker-compose up -d redis`)
- [ ] Backend started (`uvicorn app.main:app --reload`)
- [ ] Frontend started (`npm run dev`)
- [ ] Login page loads at http://localhost:5173
- [ ] Demo credentials work (admin/admin123)
- [ ] Dashboard shows real data

---

**Last Updated:** February 2026  
**Status:** 🟢 MySQL Setup Complete, Ready to Test
