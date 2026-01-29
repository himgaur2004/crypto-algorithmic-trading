#!/bin/bash

echo "🚀 Setting up Crypto Trading Bot..."
echo ""

# Check Python version
echo "📦 Checking Python version..."
python3 --version

# Create virtual environment
echo ""
echo "🔧 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
echo ""
echo "✅ Activating virtual environment..."
source venv/bin/activate

# Install backend dependencies
echo ""
echo "📥 Installing backend dependencies..."
cd backend
pip install --upgrade pip
pip install -r requirements.txt
cd ..

# Install frontend dependencies
echo ""
echo "📥 Installing frontend dependencies..."
cd dashboard
npm install
cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "To run the project:"
echo "  1. Start backend:  ./run_backend.sh"
echo "  2. Start frontend: ./run_dashboard.sh"
echo "  3. Open browser:   http://localhost:3000"
echo ""
