import json
import secrets
from datetime import datetime, timedelta, timezone
from flask import current_app
from app.extensions import db
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.models.sensor import Sensor
from app.models.sensor_event import SensorEvent
from app.models.notification import Notification
from app.models.user import User
from app.services.email_service import send_templated_email
from app.utils.validators import parse_iso_utc, ensure_utc
from app.utils.audit import log_audit

VALID_SENSOR_SLOT_STATES = {"available", "occupied", "maintenance"}


def utc_now():
    return datetime.now(timezone.utc)


def refresh_offline_sensors():
    threshold_sec = int(current_app.config.get("SENSOR_OFFLINE_THRESHOLD_SECONDS", 120))
    cutoff = utc_now() - timedelta(seconds=threshold_sec)
    candidates = Sensor.query.filter(
        Sensor.deleted_at.is_(None),
        Sensor.status == "online",
        Sensor.last_heartbeat_at.isnot(None),
    ).all()
    marked_offline = []
    for sensor in candidates:
        if ensure_utc(sensor.last_heartbeat_at) < cutoff:
            sensor.status = "offline"
            marked_offline.append(sensor)
    if marked_offline:
        db.session.commit()
    return marked_offline


def register_sensor(payload: dict, actor):
    sensor_code = payload["sensor_id"].strip().upper()
    if Sensor.query.filter_by(sensor_id=sensor_code).first():
        return None, None, f"Sensor '{sensor_code}' is already registered."

    slot = None
    area_id = payload.get("parking_area_id")
    if payload.get("slot_id"):
        slot = db.session.get(ParkingSlot, int(payload["slot_id"]))
    elif payload.get("slot_code"):
        slot = ParkingSlot.query.filter_by(
            slot_code=payload["slot_code"].strip().upper(), deleted_at=None
        ).first()

    if slot:
        if slot.sensor and not slot.sensor.deleted_at:
            return None, None, f"Slot '{slot.slot_code}' already has an assigned sensor."
        area_id = slot.parking_area_id
    elif area_id:
        area = db.session.get(ParkingArea, int(area_id))
        if not area or area.deleted_at is not None:
            return None, None, "Parking area not found."

    raw_api_key = payload.get("api_key") or f"spk_{secrets.token_urlsafe(24)}"
    sensor = Sensor(
        sensor_id=sensor_code,
        parking_area_id=area_id,
        slot_id=slot.id if slot else None,
        hardware_model=payload.get("hardware_model", "SmartPark-Ultrasonic-v2"),
        firmware_version=payload.get("firmware_version", "2.1.0"),
        status="online",
        last_heartbeat_at=utc_now(),
    )
    sensor.set_api_key(raw_api_key)
    db.session.add(sensor)
    db.session.flush()
    log_audit(actor, "REGISTER_SENSOR", "sensor", sensor.id, f"Registered {sensor_code}")
    db.session.commit()
    return sensor, raw_api_key, None


def _notify_sensor_alert(sensor: Sensor, detail: str):
    area_name = sensor.parking_area.name if sensor.parking_area else "Unassigned Area"
    recipients = User.query.filter(
        User.role == "admin", User.is_active.is_(True), User.deleted_at.is_(None)
    ).all()
    if sensor.parking_area:
        recipients.extend([op for op in sensor.parking_area.operators if op.is_active])

    seen_ids = set()
    for user in recipients:
        if user.id in seen_ids:
            continue
        seen_ids.add(user.id)
        db.session.add(
            Notification(
                user_id=user.id,
                title=f"Sensor Alert: {sensor.sensor_id}",
                message=f"Sensor {sensor.sensor_id} at {area_name}: {detail}",
                category="sensor_alert",
                channel="both",
                delivery_status="sent",
                related_entity_type="sensor",
                related_entity_id=sensor.id,
            )
        )
        email_res = send_templated_email(
            recipient=user.email,
            template_name="sensor_alert",
            context={
                "full_name": user.full_name,
                "sensor_id": sensor.sensor_id,
                "parking_area_name": area_name,
                "status": sensor.status,
                "detail": detail,
            },
        )
        # Update the just-added notification delivery status accurately
        db.session.flush()
        latest_notif = (
            Notification.query.filter_by(user_id=user.id, related_entity_id=sensor.id)
            .order_by(Notification.id.desc())
            .first()
        )
        if latest_notif:
            latest_notif.delivery_status = "sent" if email_res.get("delivered") else "failed"


def process_sensor_event(payload: dict, auth_sensor_key: str, global_secret: str = None):
    now = utc_now()
    sensor_code = str(payload.get("sensor_id", "")).strip().upper()
    event_id = str(payload.get("event_id", "")).strip()
    slot_code = str(payload.get("slot_id", "")).strip().upper()
    reported_status = str(payload.get("status", "")).strip().lower()
    ts_str = payload.get("timestamp")

    if not all([sensor_code, event_id, slot_code, reported_status, ts_str]):
        return (
            None,
            "Missing required fields: sensor_id, event_id, slot_id, status, timestamp.",
            400,
        )

    if reported_status not in VALID_SENSOR_SLOT_STATES:
        return (
            None,
            f"Invalid status '{reported_status}'. Allowed: available, occupied, maintenance.",
            400,
        )

    event_ts = parse_iso_utc(ts_str)
    if not event_ts:
        return None, "Invalid ISO-8601 timestamp format.", 400

    sensor = Sensor.query.filter_by(sensor_id=sensor_code, deleted_at=None).first()
    if not sensor:
        return None, f"Unknown sensor '{sensor_code}'.", 401

    # Authenticate sensor via per-sensor API key OR configured shared sensor secret
    configured_global = current_app.config.get("SENSOR_API_SECRET")
    key_valid = sensor.verify_api_key(auth_sensor_key) or (
        global_secret and configured_global and secrets.compare_digest(global_secret, configured_global)
    )
    if not key_valid:
        sensor.error_count += 1
        db.session.commit()
        return None, "Invalid sensor authentication credentials.", 401

    # Duplicate event check
    if SensorEvent.query.filter_by(event_id=event_id).first():
        sensor.duplicate_count += 1
        sensor.last_heartbeat_at = now
        db.session.commit()
        return None, f"Duplicate event_id '{event_id}' rejected.", 409

    # Stale timestamp check
    stale_seconds = int(current_app.config.get("SENSOR_STALE_SECONDS", 300))
    if (now - event_ts).total_seconds() > stale_seconds:
        sensor.error_count += 1
        sensor.last_heartbeat_at = now
        rejected_evt = SensorEvent(
            event_id=event_id,
            sensor_id=sensor.id,
            sensor_code=sensor_code,
            slot_id=sensor.slot_id,
            slot_code=slot_code,
            reported_status=reported_status,
            event_timestamp=event_ts,
            processing_status="stale",
            rejection_reason=f"Timestamp older than {stale_seconds}s threshold.",
            raw_payload=json.dumps(payload),
        )
        db.session.add(rejected_evt)
        db.session.commit()
        return None, "Stale event timestamp rejected.", 422

    # Slot ownership verification: sensor may only update its own assigned slot
    slot = ParkingSlot.query.filter_by(slot_code=slot_code, deleted_at=None).first()
    if not slot or sensor.slot_id != slot.id:
        sensor.error_count += 1
        sensor.last_heartbeat_at = now
        rejected_evt = SensorEvent(
            event_id=event_id,
            sensor_id=sensor.id,
            sensor_code=sensor_code,
            slot_id=slot.id if slot else None,
            slot_code=slot_code,
            reported_status=reported_status,
            event_timestamp=event_ts,
            processing_status="rejected",
            rejection_reason="Sensor is not authorized for the target parking slot.",
            raw_payload=json.dumps(payload),
        )
        db.session.add(rejected_evt)
        db.session.commit()
        return None, "Sensor is not assigned to the specified slot.", 403

    # Transactional update of slot and sensor heartbeat
    previous_slot_status = slot.status
    if slot.status == "reserved" and reported_status == "available":
        # Preserve active reserved hold unless explicitly checked in / occupied or released by reservation service
        pass
    elif slot.status != reported_status:
        slot.status = reported_status
        slot.last_status_changed_at = now

    sensor.last_heartbeat_at = now
    sensor.last_event_at = now
    if reported_status == "maintenance":
        sensor.status = "maintenance"
        _notify_sensor_alert(sensor, f"Slot {slot.slot_code} entered maintenance mode.")
    else:
        sensor.status = "online"

    event = SensorEvent(
        event_id=event_id,
        sensor_id=sensor.id,
        sensor_code=sensor_code,
        slot_id=slot.id,
        slot_code=slot.slot_code,
        reported_status=reported_status,
        event_timestamp=event_ts,
        processing_status="processed",
        raw_payload=json.dumps(payload),
    )
    db.session.add(event)
    db.session.commit()

    return (
        {
            "event": event.to_dict(),
            "slot": slot.to_dict(),
            "previous_slot_status": previous_slot_status,
        },
        None,
        201,
    )
