# ELD Trip Planner

Full-stack FMCSA HOS-compliant trip planner with Django + React.

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements.txt
python manage.py migrate
gunicorn -c gunicorn.conf.py config.wsgi:application
```

Environment overrides:
```bash
export DJANGO_DEBUG=false
export DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,api.hessamp.com
export GUNICORN_BIND=0.0.0.0:8000
```

### Backend (Docker Only)
Build the backend image:
```bash
docker build -t eld-backend ./backend
```

Run the backend container:
```bash
docker volume create eld_backend_data
docker run --rm -p 8000:8000 \
  -e DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,api.hessamp.com \
  -e DJANGO_DB_PATH=/data/db.sqlite3 \
  -v eld_backend_data:/data \
  eld-backend
```

The container is backend-only. It runs migrations and then starts Gunicorn on port `8000`. The frontend should be deployed separately and call this backend at `https://api.hessamp.com/api/`.

### Backend (Docker Compose)
For easier local startup:
```bash
docker compose up --build
```

To stop it:
```bash
docker compose down
```

To remove the persisted SQLite volume too:
```bash
docker compose down -v
```

### Frontend (development)
```bash
cd frontend
npm install
npm run dev
# Opens at http://localhost:5173
```

### Frontend (production - served via Django)
The `static_frontend/` folder already contains the built React app.
Django serves it at http://localhost:8000

### Full Stack Helper Script
```bash
./start.sh
```
This now runs database migrations and starts the Django backend with Gunicorn before launching the Vite frontend dev server.

## Features
- Route planning with distance calculation
- FMCSA 70hr/8-day HOS compliance engine
- ELD log sheets drawn on canvas (downloadable as PNG)
- Interactive map with route and stops
- Stop timeline with fuel, rest, pickup/dropoff
- 300+ US cities geocoded offline

## API
POST /api/plan-trip/
{
  "current_location": "Chicago, IL",
  "pickup_location": "St. Louis, MO", 
  "dropoff_location": "Nashville, TN",
  "current_cycle_used": 8
}
