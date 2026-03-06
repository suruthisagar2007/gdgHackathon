@echo off
REM Vaigai-Sense Startup with MySQL Backend (Windows)
REM Local MySQL, Redis only in Docker

echo.
echo ========================================
echo Vaigai-Sense Startup (MySQL Version)
echo ========================================
echo.

REM Check MySQL is running
echo Checking MySQL...
mysql -u root -p root -e "SELECT 1" >nul 2>&1
if errorlevel 1 (
  echo.
  echo ERROR: MySQL not running
  echo.
  echo Steps to start MySQL on Windows:
  echo   1. Open Services (services.msc)
  echo   2. Find "MySQL80"
  echo   3. Right-click and select "Start"
  echo.
  pause
  exit /b 1
)
echo OK - MySQL running

REM Check database exists
for /f "tokens=*" %%A in ('mysql -u root -p root -e "SHOW DATABASES LIKE 'vaigai_sense';" 2^>nul') do set DB=%%A
if "%DB%"=="" (
  echo Creating database...
  mysql -u root -p root -e "CREATE DATABASE vaigai_sense CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
  echo OK - Database created
) else (
  echo OK - Database exists
)

REM Start Redis (Docker)
echo.
echo Starting Redis (Docker)...
cd backend
docker-compose up -d redis

REM Wait for Redis
timeout /t 3 /nobreak

REM Check Redis
docker exec vaigai_redis redis-cli ping >nul 2>&1
if errorlevel 1 (
  echo ERROR: Redis failed to start
  pause
  exit /b 1
)
echo OK - Redis running

cd ..

REM Display next steps
echo.
echo ========================================
echo Infrastructure Ready!
echo ========================================
echo.
echo Next: Open 2 new terminals and run:
echo.
echo Terminal 1 (Backend):
echo   cd backend
echo   uvicorn app.main:app --reload --port 8000
echo.
echo Terminal 2 (Frontend):
echo   cd frontend
echo   npm run dev
echo.
echo Then open browser: http://localhost:5173
echo Login: admin / admin123
echo.
echo Services:
echo   Backend: http://localhost:8000
echo   Frontend: http://localhost:5173
echo   MySQL: localhost:3306
echo   Redis: localhost:6379
echo.
pause
