# Deployment Guide

This project ships with SQLite and an in-memory Channels layer so it runs
out-of-the-box for local development and demos. For a real deployment,
make the following changes.

> **Deploying to Render specifically?** The project already includes a
> `render.yaml` blueprint (free web service + free Postgres + free Redis)
> and `settings.py` already reads `DATABASE_URL` / `REDIS_URL` via
> `dj-database-url` and `django-decouple`, so you can skip straight to:
> push to GitHub → Render Dashboard → New → Blueprint → select your repo →
> Apply. See the sections below for what each setting does.
>
> **Note:** Vercel is not a good fit for this project — its serverless
> Python runtime can't hold the persistent WebSocket connections Django
> Channels needs, and its filesystem is ephemeral (no durable SQLite).
> Use Render, Railway, or Fly.io instead.

## 1. Database

SQLite is fine for small deployments but has limited write concurrency.
For production, switch to PostgreSQL:

```python
# settings.py
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME'),
        'USER': config('DB_USER'),
        'PASSWORD': config('DB_PASSWORD'),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
    }
}
```
(requires `psycopg2-binary` in requirements.txt)

## 2. Channels layer — enable Redis

Set in `.env`:
```
USE_REDIS=True
REDIS_HOST=<your-redis-host>
REDIS_PORT=6379
```
The in-memory channel layer only works within a single process; any
multi-worker deployment (Gunicorn/Daphne with >1 worker, multiple
containers, etc.) **requires** Redis so WebSocket group messages reach
sockets held by other processes.

## 3. ASGI server

Run with Daphne (already a dependency) behind a reverse proxy:

```bash
daphne -b 0.0.0.0 -p 8001 family_location_system.asgi:application
```

Or with Uvicorn workers:
```bash
pip install uvicorn
uvicorn family_location_system.asgi:application --host 0.0.0.0 --port 8001 --workers 4
```

## 4. Reverse proxy (Nginx example)

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location /ws/ {
        proxy_pass http://127.0.0.1:8001;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }

    location /static/ {
        alias /path/to/project/staticfiles/;
    }
    location /media/ {
        alias /path/to/project/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 5. Environment / security settings for production

In `.env`:
```
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=yourdomain.com
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
```

Serve everything over HTTPS (e.g. via Let's Encrypt/Certbot with Nginx) —
required for `navigator.geolocation` to work reliably in modern browsers
on non-localhost origins.

## 6. Static & media files

```bash
python manage.py collectstatic --noinput
```
Serve `/static/` and `/media/` directly via Nginx (see config above) rather
than through Django in production.

## 7. Background maintenance

Schedule via cron or Celery beat:
```bash
# Daily: purge old GPS history per LOCATION_HISTORY_RETENTION_DAYS
0 3 * * * cd /path/to/project && venv/bin/python manage.py cleanup_old_history
```

## 8. Process manager

Use systemd, Supervisor, or a container orchestrator (Docker/Kubernetes) to
keep the Daphne/Uvicorn process (and Redis, if self-hosted) running and
auto-restarting.

## 9. Email

Switch from the console backend to a real SMTP/transactional provider for
password-reset emails to actually deliver:
```
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
```
(add `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`,
`EMAIL_USE_TLS` to settings.py/`.env` as needed for your provider.)

## 10. Checklist before going live

- [ ] `DEBUG=False`, real `SECRET_KEY`, correct `ALLOWED_HOSTS`
- [ ] PostgreSQL (or another production-grade DB) instead of SQLite
- [ ] Redis-backed Channels layer
- [ ] HTTPS everywhere (required for GPS + secure cookies)
- [ ] `collectstatic` run, static files served by the web server, not Django
- [ ] Real email backend configured
- [ ] Scheduled `cleanup_old_history` job
- [ ] Regular database backups
