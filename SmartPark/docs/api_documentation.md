# SmartPark REST API Documentation

Base URL (local): `http://localhost:5000/api`

All endpoints return a consistent JSON envelope:

```json
{
  "success": true,
  "message": "Descriptive message",
  "data": {}
}
```

Error responses use:

```json
{
  "success": false,
  "message": "Error summary",
  "errors": {}
}
```

## Health Check

- `GET /api/health` — Returns service status, database connectivity (`SELECT 1`), configured AWS region, and UTC timestamp. Used by AWS ALB target group health checks.

## Authentication (`/api/auth`)

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/auth/register` | Public | Register driver account and send 6-digit email OTP |
| POST | `/api/auth/verify-email` | Public | Verify 6-digit OTP and issue JWT access + refresh tokens |
| POST | `/api/auth/resend-otp` | Public | Resend OTP respecting cooldown window |
| POST | `/api/auth/login` | Public | Authenticate verified user and return JWT pair |
| POST | `/api/auth/logout` | Bearer | Revoke current JWT `jti` in `token_blocklist` |
| POST | `/api/auth/refresh` | Refresh JWT | Issue fresh access token |
| POST | `/api/auth/forgot-password` | Public | Trigger password-reset OTP without leaking account existence |
| POST | `/api/auth/reset-password` | Public | Reset password using valid OTP |
| GET | `/api/auth/me` | Bearer | Fetch current authenticated user and profile |

## Users (`/api/users`)

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/users/profile` | Any Auth | Get profile and notification preferences |
| PUT | `/api/users/profile` | Any Auth | Update profile & vehicle info |
| PUT | `/api/users/change-password` | Any Auth | Change password |
| GET | `/api/users` | Admin | Paginated user directory with role/search filters |
| PUT | `/api/users/{id}/status` | Admin | Activate or deactivate user account |
| PUT | `/api/users/{id}/role` | Admin | Change user role (`admin`, `operator`, `driver`) |
| PUT | `/api/users/{id}/areas` | Admin | Assign parking areas to an operator |

## Parking (`/api/parking`)

| Method | Endpoint | Role | Description |
|---|---|---|---|
| GET | `/api/parking/areas` | Public | Search, filter, and sort parking areas |
| GET | `/api/parking/areas/{id}` | Public | Detailed area info and slot layout |
| POST | `/api/parking/areas` | Admin | Create parking area |
| PUT | `/api/parking/areas/{id}` | Admin | Update parking area |
| DELETE | `/api/parking/areas/{id}` | Admin | Soft-delete area (blocked if active bookings exist) |
| GET | `/api/parking/availability` | Public | Aggregated live occupancy summary (polled every 5s) |
| GET | `/api/parking/areas/{id}/slots` | Public | List slots in an area |
| POST | `/api/parking/areas/{id}/slots` | Admin | Add slot to parking area |
| GET | `/api/parking/slots/{id}` | Public | Get slot status |
| PUT | `/api/parking/slots/{id}` | Admin / Assigned Operator | Update slot status or maintenance state |

## Reservations (`/api/reservations`)

| Method | Endpoint | Role | Description |
|---|---|---|---|
| POST | `/api/reservations` | Any Auth | Transactionally reserve available slot (prevents double booking) |
| GET | `/api/reservations` | Any Auth | List role-scoped reservations |
| GET | `/api/reservations/{id}` | Owner / Assigned Operator / Admin | View booking details and status history |
| POST | `/api/reservations/{id}/cancel` | Owner / Assigned Operator / Admin | Cancel booking and release slot |
| GET | `/api/reservations/history` | Any Auth | Reservation history with status timeline |
| POST | `/api/reservations/{id}/check-in` | Operator / Admin | Mark reservation active on gate arrival |
| POST | `/api/reservations/{id}/complete` | Operator / Admin | Mark reservation completed and free slot |

## Sensors (`/api/sensors`)

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| POST | `/api/sensors/events` | `X-Sensor-Key` or `X-Sensor-Secret` | Ingest sensor event (`available`, `occupied`, `maintenance`) |
| GET | `/api/sensors` | Admin / Operator | List registered sensors |
| GET | `/api/sensors/status` | Admin / Operator | Refresh offline heartbeats and return status summary |
| GET | `/api/sensors/{id}` | Admin / Operator | Sensor metadata |
| GET | `/api/sensors/{id}/history` | Admin / Operator | Event history for sensor |
| POST | `/api/sensors/register` | Admin | Register sensor and generate one-time API key |

## Dashboards, Analytics & Notifications

- `GET /api/dashboard/admin` (Admin)
- `GET /api/dashboard/operator` (Operator / Admin)
- `GET /api/dashboard/driver` (Driver / Operator / Admin)
- `GET /api/dashboard/settings` & `PUT /api/dashboard/settings` (Admin)
- `GET /api/analytics/occupancy`, `GET /api/analytics/peak-hours`, `GET /api/analytics/parking-usage`, `GET /api/analytics/export` (CSV)
- `GET /api/notifications`, `PUT /api/notifications/{id}/read`, `PUT /api/notifications/read-all`
