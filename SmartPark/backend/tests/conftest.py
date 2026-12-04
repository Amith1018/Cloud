import os
import pytest
from app import create_app
from app.extensions import db
from app.middleware.rate_limiter import rate_limiter
from app.models.user import User, UserProfile
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.models.sensor import Sensor


@pytest.fixture
def app():
    os.environ["FLASK_ENV"] = "testing"
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()
    rate_limiter.reset()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seed_users_and_parking(app):
    with app.app_context():
        admin = User(
            full_name="Test Admin",
            email="admin@test.local",
            role="admin",
            is_verified=True,
            is_active=True,
        )
        admin.set_password("Admin@1234!")

        op = User(
            full_name="Test Operator",
            email="operator@test.local",
            role="operator",
            is_verified=True,
            is_active=True,
        )
        op.set_password("Operator@1234!")

        driver = User(
            full_name="Test Driver",
            email="driver@test.local",
            role="driver",
            is_verified=True,
            is_active=True,
        )
        driver.set_password("Driver@1234!")

        driver2 = User(
            full_name="Other Driver",
            email="driver2@test.local",
            role="driver",
            is_verified=True,
            is_active=True,
        )
        driver2.set_password("Driver@1234!")

        db.session.add_all([admin, op, driver, driver2])
        db.session.flush()
        for u in (admin, op, driver, driver2):
            db.session.add(UserProfile(user_id=u.id))

        area1 = ParkingArea(
            code="TST-01",
            name="Test Central Lot",
            address="100 Test Blvd",
            city="Singapore",
            hourly_rate=3.00,
            total_slots=2,
        )
        area2 = ParkingArea(
            code="TST-02",
            name="Unassigned Lot",
            address="200 Other St",
            city="Singapore",
            hourly_rate=2.00,
            total_slots=1,
        )
        db.session.add_all([area1, area2])
        db.session.flush()

        op.assigned_areas = [area1]

        slot1 = ParkingSlot(
            parking_area_id=area1.id,
            slot_code="SLOT_T01",
            floor_level="Level 1",
            zone="Zone A",
            status="available",
        )
        slot2 = ParkingSlot(
            parking_area_id=area1.id,
            slot_code="SLOT_T02",
            floor_level="Level 1",
            zone="Zone A",
            status="available",
        )
        slot3 = ParkingSlot(
            parking_area_id=area2.id,
            slot_code="SLOT_T03",
            floor_level="Level 1",
            zone="Zone A",
            status="available",
        )
        db.session.add_all([slot1, slot2, slot3])
        db.session.flush()

        sensor1 = Sensor(
            sensor_id="SENSOR_T01",
            parking_area_id=area1.id,
            slot_id=slot1.id,
            status="online",
        )
        sensor1.set_api_key("test-sensor-key-1")
        db.session.add(sensor1)
        db.session.commit()

        return {
            "admin_id": admin.id,
            "operator_id": op.id,
            "driver_id": driver.id,
            "driver2_id": driver2.id,
            "area1_id": area1.id,
            "area2_id": area2.id,
            "slot1_id": slot1.id,
            "slot2_id": slot2.id,
            "slot3_id": slot3.id,
            "sensor1_id": sensor1.id,
        }


def login_token(client, email, password):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.get_json()
    return resp.get_json()["data"]["access_token"]
