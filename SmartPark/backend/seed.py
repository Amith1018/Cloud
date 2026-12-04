"""
SmartPark Development Demo Data Seeder & Reset Utility.

WARNING: Demo credentials created by this script are strictly for local
development and competition demonstrations. Never use them in production.
"""

import argparse
import json
import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app import create_app
from app.extensions import db
from app.models.user import User, UserProfile, TokenBlocklist
from app.models.otp import OTPVerification
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.models.sensor import Sensor
from app.models.sensor_event import SensorEvent
from app.models.reservation import Reservation, ReservationStatusHistory
from app.models.notification import AuditLog, Notification, SystemSetting


DEMO_SENSOR_KEY = os.getenv("DEMO_SENSOR_API_KEY", "smartpark-dev-sensor-key-2026")


def utc_now():
    return datetime.now(timezone.utc)


def reset_demo_data(clear_logs: bool = False):
    """Remove records flagged with is_demo=True, and optionally clear event/audit logs."""
    demo_res_ids = [r.id for r in Reservation.query.filter_by(is_demo=True).all()]
    if demo_res_ids:
        ReservationStatusHistory.query.filter(
            ReservationStatusHistory.reservation_id.in_(demo_res_ids)
        ).delete(synchronize_session=False)
        Reservation.query.filter(Reservation.id.in_(demo_res_ids)).delete(
            synchronize_session=False
        )

    demo_sensor_ids = [s.id for s in Sensor.query.filter_by(is_demo=True).all()]
    if demo_sensor_ids:
        SensorEvent.query.filter(SensorEvent.sensor_id.in_(demo_sensor_ids)).delete(
            synchronize_session=False
        )
    SensorEvent.query.filter_by(is_demo=True).delete(synchronize_session=False)
    Sensor.query.filter_by(is_demo=True).delete(synchronize_session=False)
    ParkingSlot.query.filter_by(is_demo=True).delete(synchronize_session=False)
    ParkingArea.query.filter_by(is_demo=True).delete(synchronize_session=False)

    demo_users = User.query.filter_by(is_demo=True).all()
    for u in demo_users:
        u.assigned_areas = []
    db.session.flush()

    demo_user_ids = [u.id for u in demo_users]
    if demo_user_ids:
        Notification.query.filter(Notification.user_id.in_(demo_user_ids)).delete(
            synchronize_session=False
        )
        OTPVerification.query.filter(OTPVerification.user_id.in_(demo_user_ids)).delete(
            synchronize_session=False
        )
        TokenBlocklist.query.filter(TokenBlocklist.user_id.in_(demo_user_ids)).delete(
            synchronize_session=False
        )
        UserProfile.query.filter(UserProfile.user_id.in_(demo_user_ids)).delete(
            synchronize_session=False
        )
        User.query.filter(User.id.in_(demo_user_ids)).delete(synchronize_session=False)

    if clear_logs:
        AuditLog.query.delete(synchronize_session=False)
        SensorEvent.query.delete(synchronize_session=False)
        TokenBlocklist.query.delete(synchronize_session=False)
        OTPVerification.query.delete(synchronize_session=False)
        Notification.query.filter(Notification.category == "sensor_alert").delete(
            synchronize_session=False
        )

    db.session.commit()


def seed_demo_data():
    now = utc_now()

    if User.query.filter_by(email="admin@smartpark.demo").first():
        print("Demo data already exists. Use --reset-demo to reset and re-seed.")
        return

    # 1. Users: 1 Admin, 2 Operators, 3 Drivers (development-only demo accounts)
    admin_pw = os.getenv("DEMO_ADMIN_PASSWORD", "Admin@SmartPark2026!")
    op_pw = os.getenv("DEMO_OPERATOR_PASSWORD", "Operator@SmartPark2026!")
    drv_pw = os.getenv("DEMO_DRIVER_PASSWORD", "Driver@SmartPark2026!")

    admin = User(
        full_name="Aarav Mehta (Admin)",
        email="admin@smartpark.demo",
        phone="+65 6100 1001",
        role="admin",
        is_verified=True,
        is_active=True,
        is_demo=True,
    )
    admin.set_password(admin_pw)

    op1 = User(
        full_name="Mei Lin Tan (Operator)",
        email="operator1@smartpark.demo",
        phone="+65 6100 2001",
        role="operator",
        is_verified=True,
        is_active=True,
        is_demo=True,
    )
    op1.set_password(op_pw)

    op2 = User(
        full_name="Daniel Lim (Operator)",
        email="operator2@smartpark.demo",
        phone="+65 6100 2002",
        role="operator",
        is_verified=True,
        is_active=True,
        is_demo=True,
    )
    op2.set_password(op_pw)

    driver1 = User(
        full_name="Priya Nair",
        email="driver1@smartpark.demo",
        phone="+65 8123 4501",
        role="driver",
        is_verified=True,
        is_active=True,
        is_demo=True,
    )
    driver1.set_password(drv_pw)

    driver2 = User(
        full_name="Marcus Chen",
        email="driver2@smartpark.demo",
        phone="+65 8123 4502",
        role="driver",
        is_verified=True,
        is_active=True,
        is_demo=True,
    )
    driver2.set_password(drv_pw)

    driver3 = User(
        full_name="Sarah Wong",
        email="driver3@smartpark.demo",
        phone="+65 8123 4503",
        role="driver",
        is_verified=True,
        is_active=True,
        is_demo=True,
    )
    driver3.set_password(drv_pw)

    users = [admin, op1, op2, driver1, driver2, driver3]
    db.session.add_all(users)
    db.session.flush()

    db.session.add_all(
        [
            UserProfile(user_id=admin.id, city="Singapore", vehicle_number="SGA1001A"),
            UserProfile(user_id=op1.id, city="Singapore", vehicle_number="SGP2001B"),
            UserProfile(user_id=op2.id, city="Singapore", vehicle_number="SGP2002C"),
            UserProfile(user_id=driver1.id, city="Singapore", vehicle_number="SLX8821K", vehicle_type="ev"),
            UserProfile(user_id=driver2.id, city="Singapore", vehicle_number="SJV4410M", vehicle_type="sedan"),
            UserProfile(user_id=driver3.id, city="Singapore", vehicle_number="SBA9104Z", vehicle_type="suv"),
        ]
    )

    # 2. Five Parking Areas
    area_specs = [
        {
            "code": "MBS-01",
            "name": "Marina Bay Central Hub",
            "address": "10 Bayfront Avenue",
            "city": "Singapore",
            "parking_type": "underground",
            "latitude": Decimal("1.2834000"),
            "longitude": Decimal("103.8607000"),
            "hourly_rate": Decimal("4.50"),
            "operating_hours": "00:00 - 23:59 (24/7)",
            "contact_phone": "+65 6688 8801",
            "contact_email": "mbs-hub@smartpark.demo",
            "rules": "Height limit 2.1m. EV charging bays limited to 4 hours.",
        },
        {
            "code": "ORC-02",
            "name": "Orchard Gateway Smart Deck",
            "address": "277 Orchard Road",
            "city": "Singapore",
            "parking_type": "multi_story",
            "latitude": Decimal("1.3005000"),
            "longitude": Decimal("103.8390000"),
            "hourly_rate": Decimal("3.80"),
            "operating_hours": "06:00 - 00:00",
            "contact_phone": "+65 6688 8802",
            "contact_email": "orchard@smartpark.demo",
            "rules": "Maximum stay 24 hours. Follow directional LED bay indicators.",
        },
        {
            "code": "ONN-03",
            "name": "One-North Innovation EV Park",
            "address": "1 Fusionopolis Way",
            "city": "Singapore",
            "parking_type": "ev_hub",
            "latitude": Decimal("1.2993000"),
            "longitude": Decimal("103.7876000"),
            "hourly_rate": Decimal("2.40"),
            "operating_hours": "00:00 - 23:59 (24/7)",
            "contact_phone": "+65 6688 8803",
            "contact_email": "onenorth@smartpark.demo",
            "rules": "Priority EV charging bays on Level 1. Unplug upon full charge.",
        },
        {
            "code": "CHB-04",
            "name": "Changi Business Civic Lot",
            "address": "5 Changi Business Park Central",
            "city": "Singapore",
            "parking_type": "surface",
            "latitude": Decimal("1.3347000"),
            "longitude": Decimal("103.9631000"),
            "hourly_rate": Decimal("1.90"),
            "operating_hours": "05:30 - 23:30",
            "contact_phone": "+65 6688 8804",
            "contact_email": "changi@smartpark.demo",
            "rules": "Open-air monitored lot. Speed limit 15 km/h.",
        },
        {
            "code": "JUR-05",
            "name": "Jurong Lake District Transit Park",
            "address": "50 Jurong Gateway Road",
            "city": "Singapore",
            "parking_type": "multi_story",
            "latitude": Decimal("1.3331000"),
            "longitude": Decimal("103.7436000"),
            "hourly_rate": Decimal("2.20"),
            "operating_hours": "00:00 - 23:59 (24/7)",
            "contact_phone": "+65 6688 8805",
            "contact_email": "jurong@smartpark.demo",
            "rules": "Park-and-ride integration with MRT concourse.",
        },
    ]

    areas = []
    for spec in area_specs:
        area = ParkingArea(is_active=True, is_demo=True, total_slots=6, **spec)
        areas.append(area)
    db.session.add_all(areas)
    db.session.flush()

    # Assign operators to parking areas
    op1.assigned_areas = [areas[0], areas[1], areas[2]]
    op2.assigned_areas = [areas[3], areas[4]]

    # 3. 30 Parking Slots (6 per area) & 30 Sensors
    slot_statuses_pattern = [
        "available",
        "occupied",
        "available",
        "reserved",
        "available",
        "maintenance",
    ]
    slot_types_pattern = ["standard", "standard", "ev", "standard", "disabled", "compact"]
    all_slots = []
    all_sensors = []
    simulator_sensors = []

    sensor_idx = 1
    for area in areas:
        prefix = area.code.split("-")[0]
        for idx in range(6):
            slot_code = f"SLOT_{prefix}_{idx + 1:02d}"
            status = slot_statuses_pattern[(idx + area.id) % len(slot_statuses_pattern)]
            if status == "reserved" and area.id > 2:
                status = "available"
            slot = ParkingSlot(
                parking_area_id=area.id,
                slot_code=slot_code,
                floor_level=f"Level {(idx // 3) + 1}",
                zone=f"Zone {'A' if idx < 3 else 'B'}",
                slot_type=slot_types_pattern[idx],
                status=status,
                is_active=True,
                is_demo=True,
                last_status_changed_at=now - timedelta(minutes=idx * 7),
            )
            all_slots.append(slot)

    db.session.add_all(all_slots)
    db.session.flush()

    for slot in all_slots:
        s_code = f"SENSOR_{sensor_idx:03d}"
        sensor_status = "maintenance" if slot.status == "maintenance" else "online"
        if sensor_idx == 18:
            sensor_status = "offline"
        sensor = Sensor(
            sensor_id=s_code,
            parking_area_id=slot.parking_area_id,
            slot_id=slot.id,
            hardware_model="SmartPark-Ultrasonic-v2",
            firmware_version="2.1.0",
            status=sensor_status,
            last_heartbeat_at=now - timedelta(minutes=15 if sensor_status == "offline" else 0),
            last_event_at=now - timedelta(minutes=5),
            is_demo=True,
        )
        sensor.set_api_key(DEMO_SENSOR_KEY)
        all_sensors.append(sensor)
        simulator_sensors.append(
            {
                "sensor_id": s_code,
                "slot_id": slot.slot_code,
                "api_key": DEMO_SENSOR_KEY,
            }
        )
        sensor_idx += 1

    db.session.add_all(all_sensors)
    db.session.flush()

    # 4. Sample Sensor Events (for analytics & history)
    sample_events = []
    for i, sensor in enumerate(all_sensors[:16]):
        evt_status = "occupied" if i % 2 == 0 else "available"
        evt_time = now - timedelta(hours=i % 12, minutes=i * 3)
        sample_events.append(
            SensorEvent(
                event_id=f"DEMO_EVT_{1000 + i}",
                sensor_id=sensor.id,
                sensor_code=sensor.sensor_id,
                slot_id=sensor.slot_id,
                slot_code=sensor.slot.slot_code,
                reported_status=evt_status,
                event_timestamp=evt_time,
                processing_status="processed",
                raw_payload=json.dumps({"demo": True}),
                is_demo=True,
                created_at=evt_time,
            )
        )
    db.session.add_all(sample_events)

    # 5. Sample Reservations
    reserved_slots = [s for s in all_slots if s.status == "reserved"]
    available_slots = [s for s in all_slots if s.status == "available"]

    reservations_to_create = []
    if reserved_slots:
        s0 = reserved_slots[0]
        r1 = Reservation(
            reservation_code="SPK-DEMO-1001",
            user_id=driver1.id,
            parking_area_id=s0.parking_area_id,
            slot_id=s0.id,
            vehicle_number="SLX8821K",
            start_time=now + timedelta(minutes=20),
            end_time=now + timedelta(hours=2, minutes=20),
            duration_hours=Decimal("2.00"),
            hourly_rate=s0.parking_area.hourly_rate,
            estimated_amount=(s0.parking_area.hourly_rate * Decimal("2.00")).quantize(Decimal("0.01")),
            currency="SGD",
            status="confirmed",
            notes="EV charging required",
            expires_at=now + timedelta(minutes=35),
            is_demo=True,
        )
        reservations_to_create.append(r1)

    if len(reserved_slots) > 1:
        s1 = reserved_slots[1]
        r2 = Reservation(
            reservation_code="SPK-DEMO-1002",
            user_id=driver2.id,
            parking_area_id=s1.parking_area_id,
            slot_id=s1.id,
            vehicle_number="SJV4410M",
            start_time=now - timedelta(minutes=30),
            end_time=now + timedelta(hours=1, minutes=30),
            duration_hours=Decimal("2.00"),
            hourly_rate=s1.parking_area.hourly_rate,
            estimated_amount=(s1.parking_area.hourly_rate * Decimal("2.00")).quantize(Decimal("0.01")),
            currency="SGD",
            status="active",
            checked_in_at=now - timedelta(minutes=25),
            is_demo=True,
        )
        reservations_to_create.append(r2)

    if available_slots:
        s2 = available_slots[0]
        r3 = Reservation(
            reservation_code="SPK-DEMO-1003",
            user_id=driver1.id,
            parking_area_id=s2.parking_area_id,
            slot_id=s2.id,
            vehicle_number="SLX8821K",
            start_time=now - timedelta(days=1, hours=4),
            end_time=now - timedelta(days=1, hours=1),
            duration_hours=Decimal("3.00"),
            hourly_rate=s2.parking_area.hourly_rate,
            estimated_amount=(s2.parking_area.hourly_rate * Decimal("3.00")).quantize(Decimal("0.01")),
            currency="SGD",
            status="completed",
            completed_at=now - timedelta(days=1, hours=1),
            is_demo=True,
        )
        r4 = Reservation(
            reservation_code="SPK-DEMO-1004",
            user_id=driver3.id,
            parking_area_id=available_slots[-1].parking_area_id,
            slot_id=available_slots[-1].id,
            vehicle_number="SBA9104Z",
            start_time=now - timedelta(days=2),
            end_time=now - timedelta(days=2) + timedelta(hours=2),
            duration_hours=Decimal("2.00"),
            hourly_rate=available_slots[-1].parking_area.hourly_rate,
            estimated_amount=(available_slots[-1].parking_area.hourly_rate * Decimal("2.00")).quantize(
                Decimal("0.01")
            ),
            currency="SGD",
            status="cancelled",
            cancelled_at=now - timedelta(days=2, hours=1),
            cancellation_reason="Schedule changed",
            is_demo=True,
        )
        reservations_to_create.extend([r3, r4])

    db.session.add_all(reservations_to_create)
    db.session.flush()

    for res in reservations_to_create:
        db.session.add(
            ReservationStatusHistory(
                reservation_id=res.id,
                previous_status=None,
                new_status=res.status,
                changed_by=res.user_id,
                reason="Seeded demo reservation",
            )
        )

    db.session.add_all(
        [
            Notification(
                user_id=admin.id,
                title="Sensor Offline Alert: SENSOR_018",
                message="Sensor SENSOR_018 missed recent heartbeat window.",
                category="sensor_alert",
                channel="in_app",
                delivery_status="sent",
            ),
            Notification(
                user_id=driver1.id,
                title="Reservation Confirmed: SPK-DEMO-1001",
                message="Your parking slot at Marina Bay Central Hub is confirmed.",
                category="reservation",
                channel="in_app",
                delivery_status="sent",
            ),
        ]
    )

    if not SystemSetting.query.filter_by(setting_key="platform_name").first():
        db.session.add(
            SystemSetting(
                setting_key="platform_name",
                setting_value="SmartPark",
                description="Platform display name",
            )
        )

    db.session.commit()

    # Write simulator sensor manifest for local demo convenience
    sim_dir = os.path.join(os.path.dirname(__file__), "simulator")
    os.makedirs(sim_dir, exist_ok=True)
    with open(os.path.join(sim_dir, "sensors_manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(simulator_sensors, fh, indent=2)

    print("Seeded SmartPark demo data successfully:")
    print(f"  Users: {len(users)} | Areas: {len(areas)} | Slots: {len(all_slots)} | Sensors: {len(all_sensors)}")
    print("  Development Demo Accounts (DEV ONLY):")
    print(f"    Admin:     admin@smartpark.demo / {admin_pw}")
    print(f"    Operator1: operator1@smartpark.demo / {op_pw}")
    print(f"    Operator2: operator2@smartpark.demo / {op_pw}")
    print(f"    Driver1:   driver1@smartpark.demo / {drv_pw}")


def main():
    parser = argparse.ArgumentParser(description="SmartPark Database Seeder")
    parser.add_argument(
        "--reset-demo",
        action="store_true",
        help="Delete only demo records (is_demo=True) and re-seed fresh demo data.",
    )
    parser.add_argument(
        "--clear-demo",
        action="store_true",
        help="Delete all demo records (is_demo=True) and clear logs without re-seeding.",
    )
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        db.create_all()
        if args.clear_demo:
            reset_demo_data(clear_logs=True)
            manifest_path = os.path.join(
                os.path.dirname(__file__), "simulator", "sensors_manifest.json"
            )
            if os.path.exists(manifest_path):
                os.remove(manifest_path)
            print("All demo records and logs cleared.")
            return
        if args.reset_demo:
            reset_demo_data(clear_logs=True)
            print("Demo records cleared.")
        seed_demo_data()


if __name__ == "__main__":
    main()
