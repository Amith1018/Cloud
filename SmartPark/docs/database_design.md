# SmartPark Database Design

## Engine & Conventions

- **Database**: Amazon RDS MySQL 8.0 (`InnoDB`, `utf8mb4_unicode_ci`)
- **ORM**: Flask-SQLAlchemy with Flask-Migrate (Alembic)
- **Monetary Precision**: `DECIMAL(10, 2)` for hourly rates and estimated booking amounts
- **Timestamps**: Stored consistently in UTC (`created_at`, `updated_at`, `start_time`, `end_time`, `event_timestamp`)
- **Security**: Passwords hashed via PBKDF2-SHA256; OTP codes and sensor API keys stored strictly as salted hashes (`otp_hash`, `api_key_hash`).

## Relational Tables (`database/schema.sql`)

1. `users` — Core identity, role (`admin`, `operator`, `driver`), verification status, soft-delete flag.
2. `user_profiles` — 1:1 driver vehicle registration, type, address, notification preferences.
3. `token_blocklist` — Revoked JWT `jti` identifiers for secure logout.
4. `otp_verifications` — Hashed 6-digit OTPs with purpose, expiry (`5 min`), attempt counter, and resend cooldown tracking.
5. `parking_areas` — Parking hubs with code, address, coordinates, type, hourly rate, operating hours.
6. `operator_parking_areas` — Many-to-many join table scoping operators to assigned parking areas.
7. `parking_slots` — Individual bays (`available`, `occupied`, `reserved`, `maintenance`) with floor, zone, and slot type.
8. `sensors` — Registered IoT sensors linked 1:1 to a slot, storing hashed API key, last heartbeat, and error/duplicate counters.
9. `sensor_events` — Immutable event log with unique constraint on `event_id` for duplicate detection and processing status (`processed`, `duplicate`, `stale`, `rejected`).
10. `reservations` — Bookings with overlap checking, transactional slot lock, encrypted Aadhaar (`aadhaar_encrypted`), masked Aadhaar (`aadhaar_masked`, e.g., `XXXX-XXXX-1234` for authorized Admin/Operator views only), and lifecycle timestamps.
11. `reservation_status_history` — Full audit trail of reservation state transitions.
12. `notifications` — In-app and email notification records with delivery status.
13. `audit_logs` — Administrative and security audit trail.
14. `system_settings` — Persistent platform settings.

## Key Indexes

- `users.email` (Unique)
- `parking_slots.parking_area_id`, `parking_slots.status`
- `sensors.sensor_id` (Unique)
- `sensor_events.event_id` (Unique), `sensor_events.created_at`
- `reservations.user_id`, `reservations.slot_id`, `reservations.status`, `reservations.start_time`
