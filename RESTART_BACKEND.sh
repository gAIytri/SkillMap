#!/bin/bash

echo "🔄 Restarting Backend with OnlyOffice Fix..."
echo ""

cd "/Users/sidharthraj/Gaiytri projects/SkillMap/backend"

# Activate venv
source venv/bin/activate

echo "✅ Virtual environment activated"
echo "🚀 Starting backend on http://0.0.0.0:8000"
echo ""
echo "Changes applied:"
echo "  - BACKEND_URL: http://host.docker.internal:8000 (for OnlyOffice Docker)"
echo "  - CORS: Added http://localhost:8080"
echo ""
echo "Press Ctrl+C to stop"
echo ""

uvicorn main:app --reload --host 0.0.0.0 --port 8000
