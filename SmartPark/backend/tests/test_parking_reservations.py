from datetime import datetime, timedelta, timezone
from tests.conftest import login_token


def test_parking_area_and_slot_crud(client, seed_users_and_parking):
    admin_token = login_token(client, "admin@test.local", "Admin@1234!")
    headers = {"Authorization": f"Bearer {admin_token}"}

    create_area = client.post(
        "/api/parking/areas",
        headers=headers,
        json={
            "code": "NEW-99",
            "name": "HarbourFront Smart Lot",
            "address": "1 Maritime Square",
            "city": "Singapore",
            "hourly_rate": 3.50,
        },
    )
    assert create_area.status_code == 201
    area_id = create_area.get_json()["data"]["area"]["id"]

    create_slot = client.post(
        f"/api/parking/areas/{area_id}/slots",
        headers=headers,
        json={"slot_code": "SLOT_HF01", "floor_level": "Level 2", "slot_type": "ev"},
    )
    assert create_slot.status_code == 201
    slot_id = create_slot.get_json()["data"]["slot"]["id"]

    upd_slot = client.put(
        f"/api/parking/slots/{slot_id}",
        headers=headers,
        json={"status": "maintenance"},
    )
    assert upd_slot.status_code == 200
    assert upd_slot.get_json()["data"]["slot"]["status"] == "maintenance"

    avail = client.get("/api/parking/availability")
    assert avail.status_code == 200
    assert avail.get_json()["data"]["summary"]["total_areas"] == 3


def test_reservation_lifecycle_and_double_booking_prevention(client, seed_users_and_parking):
    drv1_token = login_token(client, "driver@test.local", "Driver@1234!")
    drv2_token = login_token(client, "driver2@test.local", "Driver@1234!")
    admin_token = login_token(client, "admin@test.local", "Admin@1234!")
    op_token = login_token(client, "operator@test.local", "Operator@1234!")
    slot1_id = seed_users_and_parking["slot1_id"]
    slot2_id = seed_users_and_parking["slot2_id"]

    start = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()

    # Invalid / missing Aadhaar rejected
    for bad_aadhaar in [None, "", "12345", "1234567890123", "12345678901A", "1234-5678-9012"]:
        payload = {
            "slot_id": slot1_id,
            "vehicle_number": "SGP1234A",
            "start_time": start,
            "duration_hours": 2,
        }
        if bad_aadhaar is not None:
            payload["aadhaar_number"] = bad_aadhaar
        bad_res = client.post(
            "/api/reservations",
            headers={"Authorization": f"Bearer {drv1_token}"},
            json=payload,
        )
        assert bad_res.status_code == 400

    # Book slot 1 with valid 12-digit Aadhaar
    res1 = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {drv1_token}"},
        json={
            "slot_id": slot1_id,
            "vehicle_number": "SGP1234A",
            "aadhaar_number": "123456789012",
            "start_time": start,
            "duration_hours": 2,
        },
    )
    assert res1.status_code == 201
    res1_data = res1.get_json()["data"]["reservation"]
    res_id = res1_data["id"]
    assert "123456789012" not in str(res1.get_json())
    assert "aadhaar_masked" not in res1_data

    # Admin and assigned Operator see masked Aadhaar only (XXXX-XXXX-9012)
    admin_list = client.get("/api/reservations", headers={"Authorization": f"Bearer {admin_token}"})
    assert admin_list.status_code == 200
    admin_res = admin_list.get_json()["data"]["reservations"][0]
    assert admin_res["aadhaar_masked"] == "XXXX-XXXX-9012"
    assert "123456789012" not in str(admin_list.get_json())

    op_dash = client.get("/api/dashboard/operator", headers={"Authorization": f"Bearer {op_token}"})
    assert op_dash.status_code == 200
    op_res = op_dash.get_json()["data"]["active_reservations"][0]
    assert op_res["aadhaar_masked"] == "XXXX-XXXX-9012"
    assert "123456789012" not in str(op_dash.get_json())

    # Driver dashboard does NOT expose Aadhaar
    drv_dash = client.get("/api/dashboard/driver", headers={"Authorization": f"Bearer {drv1_token}"})
    assert drv_dash.status_code == 200
    assert "aadhaar_masked" not in drv_dash.get_json()["data"]["upcoming_bookings"][0]

    # Double booking same slot blocked
    res_dup = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {drv2_token}"},
        json={
            "slot_id": slot1_id,
            "vehicle_number": "SGP9999B",
            "aadhaar_number": "987654321098",
            "start_time": start,
            "duration_hours": 1,
        },
    )
    assert res_dup.status_code == 409

    # Overlapping reservation for same vehicle on another slot blocked
    res_overlap_vehicle = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {drv1_token}"},
        json={
            "slot_id": slot2_id,
            "vehicle_number": "SGP1234A",
            "aadhaar_number": "123456789012",
            "start_time": start,
            "duration_hours": 1,
        },
    )
    assert res_overlap_vehicle.status_code == 409

    # Cancel reservation frees slot
    cancel = client.post(
        f"/api/reservations/{res_id}/cancel",
        headers={"Authorization": f"Bearer {drv1_token}"},
        json={"reason": "Trip postponed"},
    )
    assert cancel.status_code == 200
    assert cancel.get_json()["data"]["reservation"]["status"] == "cancelled"

    # History endpoint works
    hist = client.get(
        "/api/reservations/history",
        headers={"Authorization": f"Bearer {drv1_token}"},
    )
    assert hist.status_code == 200
    assert len(hist.get_json()["data"]["reservations"]) == 1

    # Slot 1 is available again for driver 2
    rebook = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {drv2_token}"},
        json={
            "slot_id": slot1_id,
            "vehicle_number": "SGP9999B",
            "aadhaar_number": "987654321098",
            "start_time": start,
            "duration_hours": 1,
        },
    )
    assert rebook.status_code == 201


def test_aadhaar_encryption_key_enforcement(client, app, seed_users_and_parking, monkeypatch):
    import pytest
    from cryptography.fernet import Fernet
    from app import create_app
    from app.models.reservation import Reservation

    drv_token = login_token(client, "driver@test.local", "Driver@1234!")
    slot1_id = seed_users_and_parking["slot1_id"]
    start = (datetime.now(timezone.utc) + timedelta(minutes=20)).isoformat()
    original_key = app.config["AADHAAR_ENCRYPTION_KEY"]

    try:
        # 1. Missing encryption key -> fails safely (503), never uses SECRET_KEY
        app.config["AADHAAR_ENCRYPTION_KEY"] = ""
        res_missing = client.post(
            "/api/reservations",
            headers={"Authorization": f"Bearer {drv_token}"},
            json={
                "slot_id": slot1_id,
                "vehicle_number": "SGP1111A",
                "aadhaar_number": "123456789012",
                "start_time": start,
                "duration_hours": 1,
            },
        )
        assert res_missing.status_code == 503
        with app.app_context():
            assert Reservation.query.count() == 0

        # 2. Invalid encryption key -> fails safely (503)
        app.config["AADHAAR_ENCRYPTION_KEY"] = "not-a-valid-fernet-key"
        res_invalid = client.post(
            "/api/reservations",
            headers={"Authorization": f"Bearer {drv_token}"},
            json={
                "slot_id": slot1_id,
                "vehicle_number": "SGP1111A",
                "aadhaar_number": "123456789012",
                "start_time": start,
                "duration_hours": 1,
            },
        )
        assert res_invalid.status_code == 503
        with app.app_context():
            assert Reservation.query.count() == 0

        # 3. Valid dedicated Fernet key -> encrypts cleanly and decrypts only with that key
        valid_key = Fernet.generate_key().decode("utf-8")
        app.config["AADHAAR_ENCRYPTION_KEY"] = valid_key
        res_ok = client.post(
            "/api/reservations",
            headers={"Authorization": f"Bearer {drv_token}"},
            json={
                "slot_id": slot1_id,
                "vehicle_number": "SGP1111A",
                "aadhaar_number": "123456789012",
                "start_time": start,
                "duration_hours": 1,
            },
        )
        assert res_ok.status_code == 201
        with app.app_context():
            stored = Reservation.query.first()
            assert stored is not None
            assert stored.aadhaar_encrypted != "123456789012"
            assert stored.aadhaar_masked == "XXXX-XXXX-9012"
            assert (
                Fernet(valid_key.encode("utf-8"))
                .decrypt(stored.aadhaar_encrypted.encode("utf-8"))
                .decode("utf-8")
                == "123456789012"
            )
    finally:
        app.config["AADHAAR_ENCRYPTION_KEY"] = original_key

    # 4. Production startup rejects missing or invalid AADHAAR_ENCRYPTION_KEY
    monkeypatch.setenv("AADHAAR_ENCRYPTION_KEY", "")
    with pytest.raises(RuntimeError):
        create_app("production")

    monkeypatch.setenv("AADHAAR_ENCRYPTION_KEY", "bad-key")
    with pytest.raises(RuntimeError):
        create_app("production")
