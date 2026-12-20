# Family Live Location Sharing System

A production-quality, privacy-first web application that lets family members
share live GPS location with each other **after explicit consent** — built
with Django 5, Django REST Framework, Django Channels (WebSockets), SQLite,
Bootstrap 5, and Leaflet.js/OpenStreetMap.

> **Privacy commitment:** this system never tracks anyone through a SIM
> number or phone number. Every location point originates from the
> browser/device's own GPS API, and is only ever written after the user has
> flipped an explicit, revocable consent switch (`UserProfile.location_consent`).

---

## ✨ Features

- **Authentication** — registration, login/logout, password reset & change, profile management with avatar upload
- **Family Management** — create families, invite via time-limited codes, join, remove members, per-member granular permissions
- **Live GPS Tracking** — real-time location broadcast over WebSockets, interactive Leaflet map, online/offline status, battery level
- **Location History** — full GPS trail per user, date-range filtering, route playback on map, CSV & PDF export
- **Geofencing** — circular safe zones (Home/School/Office/Custom), automatic enter/exit detection & notifications
- **Emergency SOS** — one-tap alert with live location broadcast to the whole family, resolve/false-alarm workflow
- **Notifications** — in-app + real-time WebSocket push for joins/leaves, consent changes, geofence events, SOS
- **Dashboard** — member/online/sharing counts, today's update count, recent alerts, quick map preview
- **REST API** — full DRF API (JWT + session auth) for every feature, ready for a future mobile app
- **Admin Panel** — manage users, families, location logs, geofences, alerts

## 🧱 Tech Stack

Python 3.12+, Django 5+, Django REST Framework, Django Channels, SQLite,
Bootstrap 5, Leaflet.js (OpenStreetMap), vanilla JavaScript (no frontend
build step required).

## 🚀 Quickstart

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env              # adjust values as needed

python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo_data   # optional: creates a demo family + users

# Run with WebSocket support (Daphne, via runserver):
python manage.py runserver
```

Visit **http://127.0.0.1:8000/** and log in (or use a demo account created by
`seed_demo_data`, e.g. `dad_ahmed` / `DemoPass123!`).

The Django admin is at **http://127.0.0.1:8000/admin/**.

See [`docs/INSTALLATION.md`](docs/INSTALLATION.md) for full setup details,
[`docs/API.md`](docs/API.md) for REST API documentation,
[`docs/DATABASE_SCHEMA.md`](docs/DATABASE_SCHEMA.md) for the data model, and
[`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for production deployment.

## 📁 Project Structure

```
family_location_system/   # Django project settings, ASGI/WSGI, routing
accounts/                 # Custom User, UserProfile, auth views, consent
family/                   # Family, FamilyMember, Invitation
location/                 # LiveLocation, LocationHistory, WebSocket consumer, exports
geofence/                 # Geofence, GeofenceEvent, enter/exit detection
alerts/                   # SOSAlert, SOS WebSocket consumer
notifications/            # Notification, fan-out helper, WebSocket consumer
dashboard/                # Dashboard view/stats
templates/                # Server-rendered Bootstrap 5 templates
static/                   # CSS, JS (theme toggle, Leaflet map, WebSocket clients)
media/                    # User-uploaded avatars (runtime, gitignored)
docs/                     # Documentation (this folder)
```

## 🔒 Security Notes

- CSRF protection on all forms; DRF endpoints use JWT or session auth
- Passwords hashed via Django's PBKDF2 (default) — never stored in plaintext
- Rate limiting: custom middleware for auth views + DRF throttle scopes for
  login-sensitive/high-frequency endpoints (`location_update`, `sos`)
- Every location-write endpoint (WebSocket and REST) re-checks
  `UserProfile.location_consent` before persisting anything
- Family-scoped permission checks (`IsFamilyMember`, `IsOwnerOrParent`) on
  every API endpoint that touches shared data

## 📄 License

Provided as-is for educational/portfolio use.
