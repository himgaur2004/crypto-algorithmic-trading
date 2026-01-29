#!/bin/bash

echo "🚀 Starting Crypto Trading Bot Backend..."
echo ""
echo "Features:"
echo "  ✅ 20+ Trading Strategies"
echo "  ✅ ML-Based Strategy Selection"
echo "  ✅ Dynamic Risk Management"
echo "  ✅ <100ms Latency"
echo "  ✅ CoinDCX API Integration"
echo ""

# Activate virtual environment
source venv/bin/activate

# Run backend
cd backend
python main.py
