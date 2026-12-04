import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask import current_app
from app.extensions import db
from app.models.parking_slot import ParkingSlot
from app.models.reservation import Reservation, ReservationStatusHistory
from app.models.notification import Notification
from app.services.email_service import send_templated_email
from app.utils.validators import (
    parse_iso_utc,
    ensure_utc,
    validate_aadhaar_number,
    mask_aadhaar_number,
    encrypt_aadhaar_number,
)
from app.utils.audit import log_audit


def utc_now():
    return datetime.now(timezone.utc)


def expire_stale_reservations():
    """Expire pending reservations past their confirmation deadline and release slots."""
    now = utc_now()
    stale = Reservation.query.filter(
        Reservation.status == "pending",
        Reservation.expires_at.isnot(None),
    ).all()
    expired_count = 0
    for res in stale:
        if ensure_utc(res.expires_at) < now:
            prev = res.status
            res.status = "expired"
            db.session.add(
                ReservationStatusHistory(
                    reservation_id=res.id,
                    previous_status=prev,
                    new_status="expired",
                    reason="Automatically expired by booking policy.",
                )
            )
            if res.slot and res.slot.status == "reserved":
                res.slot.status = "available"
                res.slot.last_status_changed_at = now
            expired_count += 1
    if expired_count:
        db.session.commit()
    return expired_count


def create_reservation(user, payload: dict):
    expire_stale_reservations()

    slot_id = payload.get("slot_id")
    vehicle_number = str(payload.get("vehicle_number", "")).strip().upper()
    aadhaar_raw = payload.get("aadhaar_number")
    start_str = payload.get("start_time")
    duration_hours_raw = payload.get("duration_hours")
    notes = payload.get("notes")

    if not slot_id or not vehicle_number or not start_str or not duration_hours_raw:
        return (
            None,
            "Missing required fields: slot_id, vehicle_number, aadhaar_number, start_time, duration_hours.",
            400,
        )

    ok_aadhaar, aadhaar_err = validate_aadhaar_number(aadhaar_raw)
    if not ok_aadhaar:
        return None, aadhaar_err, 400
    aadhaar_clean = str(aadhaar_raw).strip()
    enc_key = current_app.config.get("AADHAAR_ENCRYPTION_KEY", "")
    try:
        aadhaar_encrypted = encrypt_aadhaar_number(aadhaar_clean, enc_key)
    except ValueError:
        current_app.logger.error(
            "Reservation rejected: AADHAAR_ENCRYPTION_KEY is missing or invalid."
        )
        return (
            None,
            "Aadhaar encryption is not configured properly. Please contact administrator.",
            503,
        )
    aadhaar_masked = mask_aadhaar_number(aadhaar_clean)

    try:
        duration_hours = Decimal(str(duration_hours_raw))
        if duration_hours <= 0 or duration_hours > 72:
            return None, "Duration must be between 0.5 and 72 hours.", 400
    except Exception:
        return None, "Invalid duration_hours value.", 400

    start_time = parse_iso_utc(start_str)
    if not start_time:
        return None, "Invalid start_time format. Use ISO-8601 UTC.", 400

    now = utc_now()
    if start_time < now - timedelta(minutes=5):
        return None, "Reservation start time cannot be in the past.", 400

    end_time = start_time + timedelta(minutes=int(float(duration_hours) * 60))

    # Transactional lock / re-check
    slot = (
        db.session.query(ParkingSlot)
        .filter(ParkingSlot.id == int(slot_id), ParkingSlot.deleted_at.is_(None))
        .with_for_update()
        .first()
    )
    if not slot or not slot.is_active:
        return None, "Selected parking slot was not found or is inactive.", 404

    if not slot.parking_area or not slot.parking_area.is_active or slot.parking_area.deleted_at:
        return None, "Selected parking area is currently unavailable.", 400

    if slot.status != "available":
        return (
            None,
            f"Slot {slot.slot_code} is currently '{slot.status}' and cannot be reserved.",
            409,
        )

    # Check overlapping reservations for this slot
    overlapping_slot = Reservation.query.filter(
        Reservation.slot_id == slot.id,
        Reservation.status.in_(["pending", "confirmed", "active"]),
        Reservation.start_time < end_time,
        Reservation.end_time > start_time,
    ).first()
    if overlapping_slot:
        return (
            None,
            "This slot already has an overlapping reservation during the selected time window.",
            409,
        )

    # Prevent user from double-booking overlapping reservations for same vehicle
    overlapping_user = Reservation.query.filter(
        Reservation.user_id == user.id,
        Reservation.vehicle_number == vehicle_number,
        Reservation.status.in_(["pending", "confirmed", "active"]),
        Reservation.start_time < end_time,
        Reservation.end_time > start_time,
    ).first()
    if overlapping_user:
        return (
            None,
            f"Vehicle {vehicle_number} already has an overlapping active reservation.",
            409,
        )

    hourly_rate = Decimal(str(slot.parking_area.hourly_rate))
    estimated_amount = (hourly_rate * duration_hours).quantize(Decimal("0.01"))
    reservation_code = f"SPK-{now.strftime('%y%m%d')}-{secrets.token_hex(3).upper()}"
    expiry_minutes = int(current_app.config.get("RESERVATION_EXPIRY_MINUTES", 15))

    reservation = Reservation(
        reservation_code=reservation_code,
        user_id=user.id,
        parking_area_id=slot.parking_area_id,
        slot_id=slot.id,
        vehicle_number=vehicle_number,
        aadhaar_encrypted=aadhaar_encrypted,
        aadhaar_masked=aadhaar_masked,
        start_time=start_time,
        end_time=end_time,
        duration_hours=duration_hours,
        hourly_rate=hourly_rate,
        estimated_amount=estimated_amount,
        currency=slot.parking_area.currency,
        status="confirmed",
        notes=notes,
        expires_at=start_time + timedelta(minutes=expiry_minutes),
    )
    db.session.add(reservation)
    db.session.flush()

    slot.status = "reserved"
    slot.last_status_changed_at = now

    db.session.add(
        ReservationStatusHistory(
            reservation_id=reservation.id,
            previous_status=None,
            new_status="confirmed",
            changed_by=user.id,
            reason="Reservation created and confirmed by driver.",
        )
    )
    notif = Notification(
        user_id=user.id,
        title=f"Reservation Confirmed: {reservation_code}",
        message=f"Reserved slot {slot.slot_code} at {slot.parking_area.name}.",
        category="reservation",
        channel="both",
        delivery_status="pending",
        related_entity_type="reservation",
        related_entity_id=reservation.id,
    )
    db.session.add(notif)
    log_audit(
        user,
        "CREATE_RESERVATION",
        "reservation",
        reservation.id,
        f"Reserved {slot.slot_code} ({reservation_code})",
    )
    db.session.commit()

    email_res = send_templated_email(
        recipient=user.email,
        template_name="reservation_confirmation",
        context={
            "full_name": user.full_name,
            "reservation_code": reservation.reservation_code,
            "parking_area_name": slot.parking_area.name,
            "slot_code": slot.slot_code,
            "start_time": reservation.start_time.strftime("%Y-%m-%d %H:%M UTC"),
            "end_time": reservation.end_time.strftime("%Y-%m-%d %H:%M UTC"),
            "estimated_amount": f"{reservation.estimated_amount:.2f}",
            "currency": reservation.currency,
        },
    )
    notif.delivery_status = "sent" if email_res.get("delivered") else "failed"
    db.session.commit()
    reservation._email_delivery = email_res
    return reservation, None, 201


def cancel_reservation(reservation: Reservation, actor, reason: str = None):
    if reservation.status in ("completed", "cancelled", "expired"):
        return None, f"Reservation in '{reservation.status}' status cannot be cancelled.", 400

    now = utc_now()
    prev_status = reservation.status
    reservation.status = "cancelled"
    reservation.cancelled_at = now
    reservation.cancellation_reason = reason or "Cancelled by user"

    if reservation.slot and reservation.slot.status == "reserved":
        reservation.slot.status = "available"
        reservation.slot.last_status_changed_at = now

    db.session.add(
        ReservationStatusHistory(
            reservation_id=reservation.id,
            previous_status=prev_status,
            new_status="cancelled",
            changed_by=actor.id,
            reason=reservation.cancellation_reason,
        )
    )
    notif = Notification(
        user_id=reservation.user_id,
        title=f"Reservation Cancelled: {reservation.reservation_code}",
        message=f"Booking for slot {reservation.slot.slot_code} was cancelled.",
        category="reservation",
        channel="both",
        delivery_status="pending",
        related_entity_type="reservation",
        related_entity_id=reservation.id,
    )
    db.session.add(notif)
    log_audit(
        actor,
        "CANCEL_RESERVATION",
        "reservation",
        reservation.id,
        f"Cancelled {reservation.reservation_code}: {reservation.cancellation_reason}",
    )
    db.session.commit()

    email_res = {"delivered": False, "status": "skipped"}
    if reservation.user:
        email_res = send_templated_email(
            recipient=reservation.user.email,
            template_name="reservation_cancellation",
            context={
                "full_name": reservation.user.full_name,
                "reservation_code": reservation.reservation_code,
                "parking_area_name": reservation.parking_area.name if reservation.parking_area else "",
                "slot_code": reservation.slot.slot_code if reservation.slot else "",
                "reason": reservation.cancellation_reason,
            },
        )
    notif.delivery_status = "sent" if email_res.get("delivered") else "failed"
    db.session.commit()
    reservation._email_delivery = email_res
    return reservation, None, 200
