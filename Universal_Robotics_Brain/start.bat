@echo off
echo ============================================
echo   Universal Robotics Brain - Dashboard
echo ============================================
echo.

:: Check if frontend is built
if not exist "frontend\dist" (
    echo [INFO] Frontend not built. Building now...
    cd frontend
    call npm install
    call npm run build
    cd ..
)

echo [INFO] Starting backend on http://localhost:9221
echo [INFO] Dashboard will be available at http://localhost:9221
echo.
python src\main.py
