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
    slot1_id = seed_users_and_parking["slot1_id"]
    slot2_id = seed_users_and_parking["slot2_id"]

    start = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()

    # Book slot 1
    res1 = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {drv1_token}"},
        json={
            "slot_id": slot1_id,
            "vehicle_number": "SGP1234A",
            "start_time": start,
            "duration_hours": 2,
        },
    )
    assert res1.status_code == 201
    res_id = res1.get_json()["data"]["reservation"]["id"]

    # Double booking same slot blocked
    res_dup = client.post(
        "/api/reservations",
        headers={"Authorization": f"Bearer {drv2_token}"},
        json={
            "slot_id": slot1_id,
            "vehicle_number": "SGP9999B",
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
            "start_time": start,
            "duration_hours": 1,
        },
    )
    assert rebook.status_code == 201
