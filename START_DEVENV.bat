#!/bin/bash

# Windows batch equivalent - use with Git Bash or WSL

echo "🚀 Vaigai-Sense Full Stack Startup (Windows)"
echo "============================================="

# Check if running from project root
if [ ! -d "./backend" ] || [ ! -d "./frontend" ]; then
  echo "Error: Must run from project root directory"
  exit 1
fi

echo ""
echo "Starting Backend Services (Docker Compose)..."
cd backend
docker-compose up -d

echo ""
echo "Waiting for services to start (10 seconds)..."
sleep 10

echo ""
echo "✅ Backend services started"
echo "   - PostgreSQL + PostGIS on port 5432"
echo "   - Redis on port 6379"
echo "   - FastAPI on http://localhost:8000"
echo ""
echo "Starting Frontend Development Server..."
cd ../frontend

if [ ! -d "./node_modules" ]; then
  echo "Installing dependencies..."
  npm install
fi

echo ""
echo "🎨 Frontend starting on http://localhost:5173"
echo ""

npm run dev
