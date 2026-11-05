#!/bin/bash
echo "============================================"
echo "  Universal Robotics Brain - Dashboard"
echo "============================================"
echo ""

# Check if frontend is built
if [ ! -d "frontend/dist" ]; then
    echo "[INFO] Frontend not built. Building now..."
    cd frontend
    npm install
    npm run build
    cd ..
fi

echo "[INFO] Starting backend on http://localhost:9221"
echo "[INFO] Dashboard will be available at http://localhost:9221"
echo ""
python src/main.py
