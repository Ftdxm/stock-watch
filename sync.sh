#!/usr/bin/env bash
# Stock Watch — sync to GitHub
# Usage: bash sync.sh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "📊 Stock Watch — GitHub Sync"
echo ""

# Run analysis first, then sync
echo "🔍 Running analysis..."
python3 coordinator.py

echo ""
echo "📤 Syncing to GitHub..."
python3 sync.py
