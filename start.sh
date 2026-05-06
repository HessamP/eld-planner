#!/bin/bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "Starting ELD Trip Planner..."
echo ""
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173 (in dev mode)"
echo ""

# Start Django backend with Gunicorn
cd "$BACKEND_DIR"
if [ -f "venv/bin/activate" ]; then
  # Use the project virtualenv when available so gunicorn/django resolve consistently.
  . "venv/bin/activate"
fi

python manage.py migrate --noinput
gunicorn -c gunicorn.conf.py config.wsgi:application &
BACKEND_PID=$!

# Start Vite dev frontend
cd "$FRONTEND_DIR"
npm run dev &
FRONTEND_PID=$!

echo "Backend PID: $BACKEND_PID"
echo "Frontend PID: $FRONTEND_PID"
echo ""
echo "Open http://localhost:5173 in your browser"
echo "Press Ctrl+C to stop"

wait
