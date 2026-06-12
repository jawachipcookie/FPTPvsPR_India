#!/bin/bash
trap 'kill $BACKEND_PID; kill $FRONTEND_PID; exit' SIGINT SIGTERM

echo "🚀 Launching Electoral Delta Full-Stack Engine..."

# 1. Spin up Python Backend
echo "⚡ Starting FastAPI Analytics Server..."
# Assuming python is in PATH and delta.py is in the root
python -m uvicorn delta:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# 2. Spin up Frontend UI
echo "🌐 Starting Next.js Telemetry UI..."
cd electoral-delta-ui && npm run dev &
FRONTEND_PID=$!

echo "✅ Both tiers are initializing. Backend PID: $BACKEND_PID, Frontend PID: $FRONTEND_PID"
echo "Press Ctrl+C to terminate both processes."

wait $BACKEND_PID $FRONTEND_PID
