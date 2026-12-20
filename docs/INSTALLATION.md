# Installation Guide

## Prerequisites

- Python 3.12 or newer
- pip
- (Optional, recommended for production) Redis, if you want Channels to
  scale across multiple worker processes

## 1. Clone & create a virtual environment

```bash
git clone <your-fork-url> family-location-system
cd family-location-system
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

## 2. Install dependencies

```bash
pip install -r requirements.txt
```

## 3. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set at minimum:
- `DJANGO_SECRET_KEY` — generate one with
  `python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"`
- `DJANGO_DEBUG` — `True` for local dev, `False` in production
- `DJANGO_ALLOWED_HOSTS` — comma-separated hostnames

## 4. Run migrations

```bash
python manage.py makemigrations accounts family location geofence alerts notifications
python manage.py migrate
```

(The `migrations/__init__.py` files are already present in the repo, so
`makemigrations` will generate the actual migration files for you on first run.)

## 5. Create an administrator account

```bash
python manage.py createsuperuser
```

## 6. (Optional) Seed demo data

```bash
python manage.py seed_demo_data
```

This creates one demo family ("The Khan Family") with 4 users
(`dad_ahmed`, `mom_sara`, `son_ali`, `daughter_zara`, all with password
`DemoPass123!`), sample live locations, a "Home" geofence, and one resolved
SOS alert — useful for immediately seeing a populated UI.

## 7. Run the development server

```bash
python manage.py runserver
```

Because `daphne` is listed first in `INSTALLED_APPS`, Django's `runserver`
automatically serves both HTTP and WebSocket traffic (no separate ASGI
server needed for local development).

Visit:
- App: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/
- API root (browsable DRF): http://127.0.0.1:8000/api/v1/location/current/

## 8. Enabling Redis-backed Channels (recommended before production)

By default the project uses `channels.layers.InMemoryChannelLayer`, which
only works correctly with a **single** server process. For anything beyond
local development:

```bash
# In .env
USE_REDIS=True
REDIS_HOST=127.0.0.1
REDIS_PORT=6379
```

Then run a Redis server (`redis-server` locally, or a managed Redis
instance in the cloud).

## 9. Static files (production)

```bash
python manage.py collectstatic
```

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| WebSocket connects then immediately closes (code 4001) | Not logged in / session cookie not sent |
| WebSocket connects then closes (code 4003) | User is authenticated but not an active member of that family |
| Location never appears on map | Consent not granted — visit **Profile → Location Sharing** |
| `django.db.utils.OperationalError: no such table` | Migrations not run — see step 4 |
| PDF export fails | `reportlab` not installed — check `requirements.txt` install succeeded |
