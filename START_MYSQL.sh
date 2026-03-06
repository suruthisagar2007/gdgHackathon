#!/bin/bash

# Vaigai-Sense Startup with MySQL Backend
# No Docker - Local MySQL, Redis only in Docker

echo "🚀 Vaigai-Sense Startup (MySQL Version)"
echo "======================================"

# Check MySQL is running
echo ""
echo "🔍 Checking MySQL..."
if mysql -u root -p root -e "SELECT 1" &> /dev/null; then
  echo "✅ MySQL running"
else
  echo "❌ MySQL not running - Start MySQL service first"
  echo "   Windows: Services > MySQL80 > Start"
  echo "   macOS: brew services start mysql"
  echo "   Linux: sudo systemctl start mysql"
  exit 1
fi

# Check database exists
DB_CHECK=$(mysql -u root -p root -e "SHOW DATABASES LIKE 'vaigai_sense';" 2>/dev/null)
if [ -z "$DB_CHECK" ]; then
  echo "📦 Creating database..."
  mysql -u root -p root -e "CREATE DATABASE vaigai_sense CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
  echo "✅ Database created"
else
  echo "✅ Database exists"
fi

# Start Redis (Docker)
echo ""
echo "🚀 Starting Redis (Docker)..."
cd backend
docker-compose up -d redis

# Wait for Redis
sleep 3

# Check Redis
if docker exec vaigai_redis redis-cli ping &> /dev/null; then
  echo "✅ Redis running"
else
  echo "❌ Redis failed to start"
  exit 1
fi

cd ..

# Display next steps
echo ""
echo "======================================"
echo "✅ Infrastructure Ready!"
echo "======================================"
echo ""
echo "📋 Next: Start services in separate terminals:"
echo ""
echo "Terminal 1 (Backend):"
echo "  cd backend"
echo "  uvicorn app.main:app --reload --port 8000"
echo ""
echo "Terminal 2 (Frontend):"
echo "  cd frontend"
echo "  npm run dev"
echo ""
echo "Then open: http://localhost:5173"
echo "Login with: admin / admin123"
echo ""
echo "📡 Services:"
echo "   Backend: http://localhost:8000"
echo "   Frontend: http://localhost:5173"
echo "   MySQL: localhost:3306"
echo "   Redis: localhost:6379"
echo ""
