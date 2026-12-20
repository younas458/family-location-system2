# Database Schema

SQLite (`db.sqlite3`), managed entirely through Django ORM migrations.

## accounts

**User** (extends `AbstractUser`)
| Field | Type | Notes |
|---|---|---|
| id | PK | |
| username, first_name, last_name, email | — | `email` unique |
| role | choice | `admin` / `parent` / `member` |
| email_verified | bool | |
| is_active_session | bool | true while actively sharing GPS |
| password | — | hashed (PBKDF2) |

**UserProfile** (1:1 with User)
| Field | Type | Notes |
|---|---|---|
| user | FK → User | |
| avatar | ImageField | |
| phone_number | str | contact only, never used for tracking |
| location_consent | bool | GDPR-style opt-in |
| location_consent_given_at / revoked_at | datetime | audit trail |
| theme_preference | choice | light/dark/auto |
| battery_level | int | 0–100 |

## family

**Family**
| id, name, description, created_by (FK→User), created_at, updated_at |

**FamilyMember** (through-model, Family ↔ User)
| Field | Notes |
|---|---|
| family, user | FKs, unique together |
| role | owner / parent / member |
| can_view_all_locations, can_view_history, can_manage_geofences, can_invite_members, can_remove_members | granular permission flags |
| is_active, joined_at, left_at | |

**Invitation**
| Field | Notes |
|---|---|
| family, code (unique, 8-char) | |
| invited_email | optional restriction |
| invited_role, max_uses, use_count, status, expires_at | |
| created_by, accepted_by | FK → User |

## location

**LiveLocation** (1 row per user — latest fix only)
| user (1:1), family, latitude, longitude, accuracy_meters, address, battery_level, is_sharing, updated_at |

**LocationHistory** (append-only log)
| user, family, latitude, longitude, accuracy_meters, address, battery_level, recorded_at (indexed) |

## geofence

**Geofence**
| family, name, zone_type (home/school/office/custom), latitude, longitude, radius_meters, notify_on_enter, notify_on_exit, is_active, created_by |

**GeofenceMembership** (internal state, not exposed via API)
| geofence, user, is_inside | used to detect enter/exit transitions |

**GeofenceEvent** (audit log)
| geofence, user, event_type (enter/exit), latitude, longitude, occurred_at |

## alerts

**SOSAlert**
| family, triggered_by (FK→User), latitude, longitude, address, message, status (active/resolved/false_alarm), triggered_at, resolved_at, resolved_by |

## notifications

**Notification**
| recipient (FK→User), actor (FK→User, nullable), family (nullable), notification_type, message, is_read, created_at |

---

## Entity Relationship Summary

```
User ──1:1── UserProfile
User ──M:N── Family   (through FamilyMember)
Family ──1:N── Invitation
Family ──1:N── LiveLocation, LocationHistory
Family ──1:N── Geofence ──1:N── GeofenceEvent
Family ──1:N── SOSAlert
Family ──1:N── Notification
User ──1:N── LiveLocation (1:1 really — one live row per user)
User ──1:N── LocationHistory, GeofenceEvent, SOSAlert (as triggerer), Notification (as recipient)
```

## Indexing notes

- `LocationHistory`: composite indexes on `(user, recorded_at)` and
  `(family, recorded_at)` to keep date-range + per-user filtering fast as
  history grows.
- `Notification`: index on `(recipient, is_read)` for fast unread-count
  queries (used by the nav bell badge on every page load).
- Old `LocationHistory` rows are purged by
  `python manage.py cleanup_old_history` (retention configurable via
  `LOCATION_HISTORY_RETENTION_DAYS`).
