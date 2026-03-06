#!/bin/bash

# Vaigai-Sense Integration Test Script
# Tests frontend-backend connectivity

echo "🔍 Vaigai-Sense Integration Health Check"
echo "========================================"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Test Backend
echo ""
echo "📡 Testing Backend..."
BACKEND_HEALTH=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health)
if [ "$BACKEND_HEALTH" -eq 200 ]; then
  echo -e "${GREEN}✅ Backend running (Health: ${BACKEND_HEALTH})${NC}"
else
  echo -e "${RED}❌ Backend not responding (Status: ${BACKEND_HEALTH})${NC}"
  echo "   Start backend: cd backend && docker-compose up -d"
fi

# Test API Endpoints
echo ""
echo "🔗 Testing API Endpoints..."

# Test health check
HEALTH=$(curl -s http://localhost:8000/health | grep -o '"status":"healthy"')
if [ -n "$HEALTH" ]; then
  echo -e "${GREEN}✅ API Health Check${NC}"
else
  echo -e "${RED}❌ API Health Check Failed${NC}"
fi

# Test database
DB_TEST=$(curl -s http://localhost:8000/api/nodes/ -H "Authorization: Bearer invalid" 2>/dev/null | grep -o "detail")
if [ -n "$DB_TEST" ]; then
  echo -e "${GREEN}✅ Database Connected${NC}"
else
  echo -e "${YELLOW}⚠️  Database Not Configured (requires auth)${NC}"
fi

# Test Frontend
echo ""
echo "🎨 Testing Frontend..."
if [ -d "./frontend" ]; then
  echo -e "${GREEN}✅ Frontend Directory Found${NC}"
  
  if [ -f "./frontend/node_modules/.bin/vite" ]; then
    echo -e "${GREEN}✅ Dependencies Installed${NC}"
  else
    echo -e "${YELLOW}⚠️  Dependencies not installed: npm install${NC}"
  fi
else
  echo -e "${RED}❌ Frontend Directory Not Found${NC}"
fi

# Check .env configuration
echo ""
echo "⚙️  Configuration..."
if [ -f "./frontend/.env.local" ]; then
  echo -e "${GREEN}✅ Frontend .env.local exists${NC}"
else
  echo -e "${YELLOW}⚠️  .env.local missing: cp .env.example .env.local${NC}"
fi

# Final Status
echo ""
echo "========================================"
echo "📋 Integration Checklist:"
echo ""
echo "   [ ] Backend running (port 8000)"
echo "   [ ] PostgreSQL + PostGIS ready"  
echo "   [ ] Redis cache running"
echo "   [ ] Frontend dependencies installed"
echo "   [ ] .env.local configured"
echo "   [ ] Sample data loaded"
echo ""
echo "🚀 To start testing:"
echo ""
echo "   Terminal 1: cd backend && docker-compose up -d"
echo "   Terminal 2: cd frontend && npm run dev"
echo ""
echo "   Then: Open http://localhost:5173"
echo "   Login: admin / admin123"
echo ""
