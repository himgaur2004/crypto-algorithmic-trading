#!/bin/bash

# Quick Start Script for Crypto Trading Bot
# Automatically starts both backend and dashboard

echo "🚀 Starting Crypto Trading Bot..."
echo ""

# Check if we're in the right directory
if [ ! -f "backend/main.py" ]; then
    echo "❌ Error: Please run this script from the project root directory"
    exit 1
fi

# Start backend in background
echo "📡 Starting Backend API..."
cd backend
python3 main.py > ../backend.log 2>&1 &
BACKEND_PID=$!
echo "   Backend PID: $BACKEND_PID"
cd ..

# Wait for backend to start
echo "   Waiting for backend to initialize..."
sleep 5

# Check if backend is running
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
    echo "   ✅ Backend started successfully on port 8000"
else
    echo "   ❌ Backend failed to start. Check backend.log for errors."
    exit 1
fi

# Start dashboard in background
echo ""
echo "🎨 Starting Dashboard..."
cd dashboard
npm start > ../dashboard.log 2>&1 &
DASHBOARD_PID=$!
echo "   Dashboard PID: $DASHBOARD_PID"
cd ..

# Wait for dashboard to start
echo "   Waiting for dashboard to compile..."
sleep 15

# Check if dashboard is running
if curl -s http://localhost:3000 > /dev/null 2>&1; then
    echo "   ✅ Dashboard started successfully on port 3000"
else
    echo "   ⚠️  Dashboard may still be compiling. Check dashboard.log"
fi

echo ""
echo "=========================================="
echo "✅ CRYPTO TRADING BOT IS RUNNING!"
echo "=========================================="
echo ""
echo "📊 Access Points:"
echo "   • Dashboard:   http://localhost:3000"
echo "   • Backend API: http://localhost:8000"
echo "   • API Docs:    http://localhost:8000/docs"
echo ""
echo "📋 Process IDs:"
echo "   • Backend:  $BACKEND_PID"
echo "   • Dashboard: $DASHBOARD_PID"
echo ""
echo "📝 Logs:"
echo "   • Backend:  tail -f backend.log"
echo "   • Dashboard: tail -f dashboard.log"
echo ""
echo "🛑 To stop:"
echo "   • kill $BACKEND_PID $DASHBOARD_PID"
echo "   • or use: ./stop.sh"
echo ""
echo "🔄 The dashboard will auto-refresh every 5 seconds with LIVE data!"
echo ""

# Save PIDs for stop script
echo "$BACKEND_PID" > .backend.pid
echo "$DASHBOARD_PID" > .dashboard.pid
