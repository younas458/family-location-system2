# REST API Documentation

Base URL: `/api/v1/`

Authentication: **JWT** (`Authorization: Bearer <token>`) via
`/api/v1/token/`, or **session auth** (cookie, when calling from the
browser app itself — CSRF token required for unsafe methods).

All endpoints require authentication unless marked **Public**.

---

## Auth & Accounts (`/api/v1/accounts/`, `/api/v1/token/`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/v1/accounts/register/` | **Public.** Create a new user account |
| POST | `/api/v1/token/` | **Public.** Obtain JWT access + refresh token pair (`username`, `password`) |
| POST | `/api/v1/token/refresh/` | **Public.** Refresh an access token |
| POST | `/api/v1/token/verify/` | **Public.** Verify a token is still valid |
| GET | `/api/v1/accounts/me/` | Get the authenticated user's profile |
| PATCH | `/api/v1/accounts/me/` | Update the authenticated user's profile |
| POST | `/api/v1/accounts/consent/` | Toggle GPS-sharing consent: `{"consent": true\|false}` |

## Family Management (`/api/v1/family/`)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/families/` | List families the user belongs to |
| POST | `/families/` | Create a new family (`name`, `description`) |
| GET | `/families/{id}/` | Family detail incl. member list |
| PATCH/DELETE | `/families/{id}/` | Update/delete a family |
| GET | `/families/{id}/members/` | List active members |
| POST | `/families/{id}/invite/` | Create an invitation (owner/parent only) |
| POST | `/families/{id}/remove-member/{member_id}/` | Remove a member (owner/parent only) |
| POST | `/join/` | Join a family: `{"code": "ABC12345"}` |

## Live Location (`/api/v1/location/`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/update/` | HTTP fallback for pushing a GPS fix (WebSocket is primary path). Body: `{family, latitude, longitude, accuracy?, battery?, address?}` |
| GET | `/current/?family={id}` | Current live positions of all family members |
| GET | `/history/?family={id}&user={id}&date_from=YYYY-MM-DD&date_to=YYYY-MM-DD` | Filtered location history |
| GET | `/history/export/?family={id}&format=csv\|pdf&...` | Export history as CSV or PDF |

### WebSocket: `/ws/location/{family_id}/`

Client → server:
```json
{"type": "location.update", "latitude": 24.7136, "longitude": 46.6753, "accuracy": 12.4, "battery": 78, "address": "Riyadh"}
```

Server → client (broadcast to all family members, including sender):
```json
{"type": "location.update", "user_id": 5, "full_name": "Sara Khan", "latitude": 24.7136, "longitude": 46.6753, "battery": 78, "updated_at": "...", "is_online": true}
```

On connect, the server immediately sends a `location.snapshot` message with
everyone's last-known position.

## Geofencing (`/api/v1/geofence/`)

| Method | Endpoint | Description |
|---|---|---|
| GET/POST | `/geofences/?family={id}` | List / create safe zones |
| GET/PATCH/DELETE | `/geofences/{id}/` | Retrieve / update / delete a zone |
| GET | `/events/?family={id}` | Enter/exit event audit log |

Geofence transitions are evaluated automatically server-side every time a
new GPS fix is accepted (via `geofence.utils.evaluate_geofences_for_user`),
for both the WebSocket and REST update paths.

## Emergency Alerts (`/api/v1/alerts/`)

| Method | Endpoint | Description |
|---|---|---|
| POST | `/sos/trigger/` | Trigger an SOS: `{family, latitude, longitude, address?, message?}` |
| GET | `/sos/?family={id}&status=active` | List alerts |
| POST | `/sos/{id}/resolve/` | Resolve an alert: `{"false_alarm": false}` |

### WebSocket: `/ws/sos/{family_id}/`
Receives `sos.alert` and `sos.resolved` push events the moment they happen.

## Notifications (`/api/v1/notifications/`)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/?unread=true` | List notifications for the current user |
| POST | `/{id}/read/` | Mark one notification as read |
| POST | `/read-all/` | Mark all as read |

### WebSocket: `/ws/notifications/`
Personal stream; receives `notification.new` for every event relevant to
the connected user, regardless of which family/page they're viewing.

---

## Error format

All errors follow DRF's default shape:
```json
{"detail": "Human readable message."}
```
or, for validation errors, a field-keyed object:
```json
{"latitude": ["This field is required."]}
```

## Rate Limits

| Scope | Rate |
|---|---|
| Anonymous | 30/minute |
| Authenticated (default) | 300/minute |
| `location_update` | 120/minute |
| `sos` | 10/minute |

Server-rendered auth views (`/accounts/login/`, `/accounts/register/`,
`/accounts/password-reset/`) are separately rate-limited by IP via
`accounts.middleware.RateLimitMiddleware`.
