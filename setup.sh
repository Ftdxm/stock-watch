#!/usr/bin/env bash
# Stock Watch — setup for a new Hermes session
echo "📦 Installing dependencies..."
pip install -q yfinance plotly ta 2>/dev/null && echo "   ✅ Dependencies ready"
mkdir -p /vault/StockWatch/reports
echo "✅ Ready! Run: python3 /vault/StockWatch/coordinator.py"
