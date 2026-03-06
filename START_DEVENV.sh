#!/bin/bash

# Vaigai-Sense Full Stack Startup
# Starts backend and frontend in development mode

echo "🚀 Starting Vaigai-Sense Full Stack"
echo "===================================="

# Check if running from project root
if [ ! -d "./backend" ] || [ ! -d "./frontend" ]; then
  echo "❌ Error: Must run from project root directory"
  exit 1
fi

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Start Backend
echo ""
echo -e "${YELLOW}Starting Backend Services${NC}"
echo "📡 Starting: database, redis, api, workers..."
cd backend
docker-compose up -d
BACKEND_PID=$!

# Wait for backend to be ready
echo "⏳ Waiting for backend to start..."
sleep 10

# Check backend health
HEALTH_CHECK=$(curl -s http://localhost:8000/health | grep -c "healthy")
if [ $HEALTH_CHECK -eq 1 ]; then
  echo -e "${GREEN}✅ Backend ready at http://localhost:8000${NC}"
  echo "   API Docs: http://localhost:8000/docs"
else
  echo -e "${YELLOW}⚠️  Backend still starting, check: docker-compose logs -f${NC}"
fi

cd ..

# Start Frontend
echo ""
echo -e "${YELLOW}Starting Frontend${NC}"
echo "🎨 Install dependencies (if needed)..."
cd frontend

# Check if node_modules exists
if [ ! -d "./node_modules" ]; then
  npm install
fi

echo -e "${GREEN}Starting dev server${NC}"
npm run dev &
FRONTEND_PID=$!

cd ..

# Print Summary
echo ""
echo "===================================="
echo -e "${GREEN}✅ Vaigai-Sense Running!${NC}"
echo "===================================="
echo ""
echo "📍 Services:"
echo "   Backend API: http://localhost:8000"
echo "   Frontend: http://localhost:5173"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "🔑 Demo Credentials:"
echo "   Username: admin"
echo "   Password: admin123"
echo ""
echo "📊 Service Status:"
echo "   Backend: $(curl -s -o /dev/null -w '%{http_code}' http://localhost:8000/health)"
echo "   Frontend: Starting on port 5173"
echo ""
echo "📋 Next Steps:"
echo "   1. Open http://localhost:5173 in browser"
echo "   2. Login with admin/admin123"
echo "   3. See live dashboard with predictions"
echo "   4. Monitor /backend logs: docker-compose logs -f backend"
echo ""
echo "⏹️  To stop, press Ctrl+C"
echo ""

wait
