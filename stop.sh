#!/bin/bash

# Stop Script for Crypto Trading Bot

echo "🛑 Stopping Crypto Trading Bot..."
echo ""

# Read PIDs from files
if [ -f ".backend.pid" ]; then
    BACKEND_PID=$(cat .backend.pid)
    echo "Stopping Backend (PID: $BACKEND_PID)..."
    kill $BACKEND_PID 2>/dev/null
    rm .backend.pid
    echo "✅ Backend stopped"
else
    echo "⚠️  No backend PID file found"
fi

if [ -f ".dashboard.pid" ]; then
    DASHBOARD_PID=$(cat .dashboard.pid)
    echo "Stopping Dashboard (PID: $DASHBOARD_PID)..."
    kill $DASHBOARD_PID 2>/dev/null
    rm .dashboard.pid
    echo "✅ Dashboard stopped"
else
    echo "⚠️  No dashboard PID file found"
fi

# Also try to kill by port (backup method)
echo ""
echo "Checking for processes on ports 8000 and 3000..."
lsof -ti:8000 | xargs kill -9 2>/dev/null && echo "✅ Killed process on port 8000" || echo "   No process on port 8000"
lsof -ti:3000 | xargs kill -9 2>/dev/null && echo "✅ Killed process on port 3000" || echo "   No process on port 3000"

echo ""
echo "✅ All services stopped!"
