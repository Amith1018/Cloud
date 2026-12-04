from datetime import datetime, timedelta, timezone
from app.extensions import db
from app.models.sensor import Sensor
from tests.conftest import login_token


def test_sensor_events_validation_duplicate_stale_and_offline(client, app, seed_users_and_parking):
    now = datetime.now(timezone.utc)

    # 1. Valid sensor event
    ok = client.post(
        "/api/sensors/events",
        headers={"X-Sensor-Key": "test-sensor-key-1"},
        json={
            "sensor_id": "SENSOR_T01",
            "event_id": "EVT_VALID_001",
            "slot_id": "SLOT_T01",
            "status": "occupied",
            "timestamp": now.isoformat(),
        },
    )
    assert ok.status_code == 201
    assert ok.get_json()["data"]["slot"]["status"] == "occupied"

    # 2. Duplicate event rejected
    dup = client.post(
        "/api/sensors/events",
        headers={"X-Sensor-Key": "test-sensor-key-1"},
        json={
            "sensor_id": "SENSOR_T01",
            "event_id": "EVT_VALID_001",
            "slot_id": "SLOT_T01",
            "status": "available",
            "timestamp": now.isoformat(),
        },
    )
    assert dup.status_code == 409

    # 3. Invalid sensor authentication
    bad_auth = client.post(
        "/api/sensors/events",
        headers={"X-Sensor-Key": "wrong-key"},
        json={
            "sensor_id": "SENSOR_T01",
            "event_id": "EVT_BAD_AUTH",
            "slot_id": "SLOT_T01",
            "status": "available",
            "timestamp": now.isoformat(),
        },
    )
    assert bad_auth.status_code == 401

    # 4. Stale timestamp rejected
    stale = client.post(
        "/api/sensors/events",
        headers={"X-Sensor-Key": "test-sensor-key-1"},
        json={
            "sensor_id": "SENSOR_T01",
            "event_id": "EVT_STALE_001",
            "slot_id": "SLOT_T01",
            "status": "available",
            "timestamp": (now - timedelta(minutes=20)).isoformat(),
        },
    )
    assert stale.status_code == 422

    # 5. Unauthorized slot update by sensor (SLOT_T02 belongs to no sensor / not SENSOR_T01)
    wrong_slot = client.post(
        "/api/sensors/events",
        headers={"X-Sensor-Key": "test-sensor-key-1"},
        json={
            "sensor_id": "SENSOR_T01",
            "event_id": "EVT_WRONG_SLOT",
            "slot_id": "SLOT_T02",
            "status": "occupied",
            "timestamp": now.isoformat(),
        },
    )
    assert wrong_slot.status_code == 403

    # 6. Sensor offline detection when heartbeat ages past threshold
    with app.app_context():
        sensor = Sensor.query.filter_by(sensor_id="SENSOR_T01").first()
        sensor.last_heartbeat_at = now - timedelta(minutes=10)
        db.session.commit()

    admin_token = login_token(client, "admin@test.local", "Admin@1234!")
    status_resp = client.get(
        "/api/sensors/status",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert status_resp.status_code == 200
    assert status_resp.get_json()["data"]["summary"]["offline"] == 1


def test_role_based_access_and_rate_limiting(client, app, seed_users_and_parking):
    admin_token = login_token(client, "admin@test.local", "Admin@1234!")
    op_token = login_token(client, "operator@test.local", "Operator@1234!")
    drv_token = login_token(client, "driver@test.local", "Driver@1234!")

    # Driver blocked from admin and operator endpoints
    assert client.get("/api/dashboard/admin", headers={"Authorization": f"Bearer {drv_token}"}).status_code == 403
    assert client.get("/api/dashboard/operator", headers={"Authorization": f"Bearer {drv_token}"}).status_code == 403
    assert client.get("/api/users", headers={"Authorization": f"Bearer {drv_token}"}).status_code == 403

    # Operator blocked from admin-only endpoints & unassigned parking areas
    assert client.get("/api/dashboard/admin", headers={"Authorization": f"Bearer {op_token}"}).status_code == 403
    assert client.post(
        "/api/parking/areas",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"code": "X", "name": "X", "address": "X", "city": "X"},
    ).status_code == 403

    slot3_id = seed_users_and_parking["slot3_id"]
    slot1_id = seed_users_and_parking["slot1_id"]
    # Unassigned area slot -> 403
    assert client.put(
        f"/api/parking/slots/{slot3_id}",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"status": "maintenance"},
    ).status_code == 403
    # Assigned area slot -> 200
    assert client.put(
        f"/api/parking/slots/{slot1_id}",
        headers={"Authorization": f"Bearer {op_token}"},
        json={"status": "maintenance"},
    ).status_code == 200

    # Admin analytics & CSV export
    assert client.get("/api/analytics/occupancy", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200
    assert client.get("/api/analytics/peak-hours", headers={"Authorization": f"Bearer {admin_token}"}).status_code == 200
    csv_resp = client.get("/api/analytics/export", headers={"Authorization": f"Bearer {admin_token}"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type

    # Admin creates a new operator with assigned parking area
    area1_id = seed_users_and_parking["area1_id"]
    create_op = client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "full_name": "Created Operator",
            "email": "created.op@test.local",
            "password": "Operator@1234!",
            "role": "operator",
            "area_ids": [area1_id],
        },
    )
    assert create_op.status_code == 201
    created_data = create_op.get_json()["data"]["user"]
    assert created_data["role"] == "operator"
    assert area1_id in created_data["assigned_area_ids"]

    # Non-admin cannot create users via /api/users
    assert client.post(
        "/api/users",
        headers={"Authorization": f"Bearer {drv_token}"},
        json={
            "full_name": "Unauthorized Op",
            "email": "unauth.op@test.local",
            "password": "Operator@1234!",
        },
    ).status_code == 403

    # Invalid JWT rejected
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    # Rate limit enforcement test
    app.config["ENFORCE_RATE_LIMIT_IN_TESTS"] = True
    try:
        hit_429 = False
        for _ in range(18):
            r = client.post("/api/auth/login", json={"email": "driver@test.local", "password": "wrong"})
            if r.status_code == 429:
                hit_429 = True
                break
        assert hit_429
    finally:
        app.config["ENFORCE_RATE_LIMIT_IN_TESTS"] = False
