from datetime import datetime, timezone
from app.extensions import db
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.models.reservation import Reservation
from app.utils.audit import log_audit


def utc_now():
    return datetime.now(timezone.utc)


def list_parking_areas(
    search: str = None,
    city: str = None,
    parking_type: str = None,
    min_available: int = None,
    min_price: float = None,
    max_price: float = None,
    only_available: bool = False,
    sort_by: str = "name",
    include_inactive: bool = False,
    operator_user=None,
):
    query = ParkingArea.query.filter(ParkingArea.deleted_at.is_(None))
    if not include_inactive:
        query = query.filter(ParkingArea.is_active.is_(True))

    if operator_user and operator_user.role == "operator":
        assigned_ids = [a.id for a in operator_user.assigned_areas if a.deleted_at is None]
        if not assigned_ids:
            return []
        query = query.filter(ParkingArea.id.in_(assigned_ids))

    if city:
        query = query.filter(ParkingArea.city.ilike(f"%{city.strip()}%"))
    if parking_type:
        query = query.filter(ParkingArea.parking_type == parking_type.strip())
    if min_price is not None:
        query = query.filter(ParkingArea.hourly_rate >= min_price)
    if max_price is not None:
        query = query.filter(ParkingArea.hourly_rate <= max_price)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            db.or_(
                ParkingArea.name.ilike(term),
                ParkingArea.address.ilike(term),
                ParkingArea.city.ilike(term),
                ParkingArea.code.ilike(term),
            )
        )

    areas = [area.to_dict() for area in query.all()]

    if only_available:
        areas = [a for a in areas if a["available_slots"] > 0]
    if min_available is not None:
        areas = [a for a in areas if a["available_slots"] >= min_available]

    if sort_by == "price_asc":
        areas.sort(key=lambda a: a["hourly_rate"])
    elif sort_by == "price_desc":
        areas.sort(key=lambda a: a["hourly_rate"], reverse=True)
    elif sort_by == "availability":
        areas.sort(key=lambda a: a["available_slots"], reverse=True)
    else:
        areas.sort(key=lambda a: a["name"].lower())

    return areas


def create_parking_area(payload: dict, actor):
    code = payload["code"].strip().upper()
    if ParkingArea.query.filter_by(code=code).first():
        return None, f"Parking area code '{code}' already exists."

    area = ParkingArea(
        code=code,
        name=payload["name"].strip(),
        address=payload["address"].strip(),
        city=payload["city"].strip(),
        parking_type=payload.get("parking_type", "multi_story"),
        latitude=payload.get("latitude"),
        longitude=payload.get("longitude"),
        total_slots=int(payload.get("total_slots", 0)),
        hourly_rate=payload.get("hourly_rate", 2.50),
        currency=payload.get("currency", "SGD"),
        operating_hours=payload.get("operating_hours", "00:00 - 23:59 (24/7)"),
        contact_phone=payload.get("contact_phone"),
        contact_email=payload.get("contact_email"),
        rules=payload.get("rules"),
        is_active=bool(payload.get("is_active", True)),
    )
    db.session.add(area)
    db.session.flush()
    log_audit(actor, "CREATE_PARKING_AREA", "parking_area", area.id, f"Created {area.code}")
    db.session.commit()
    return area, None


def update_parking_area(area: ParkingArea, payload: dict, actor):
    updatable = [
        "name",
        "address",
        "city",
        "parking_type",
        "latitude",
        "longitude",
        "hourly_rate",
        "currency",
        "operating_hours",
        "contact_phone",
        "contact_email",
        "rules",
        "is_active",
    ]
    for field in updatable:
        if field in payload:
            setattr(area, field, payload[field])
    log_audit(actor, "UPDATE_PARKING_AREA", "parking_area", area.id, f"Updated {area.code}")
    db.session.commit()
    return area


def delete_parking_area(area: ParkingArea, actor):
    active_res = Reservation.query.filter(
        Reservation.parking_area_id == area.id,
        Reservation.status.in_(["pending", "confirmed", "active"]),
    ).count()
    if active_res > 0:
        return False, "Cannot delete parking area with active or confirmed reservations."

    area.deleted_at = utc_now()
    area.is_active = False
    for slot in area.slots.all():
        slot.deleted_at = utc_now()
        slot.is_active = False
    log_audit(actor, "DELETE_PARKING_AREA", "parking_area", area.id, f"Soft deleted {area.code}")
    db.session.commit()
    return True, None


def create_parking_slot(area: ParkingArea, payload: dict, actor):
    slot_code = payload["slot_code"].strip().upper()
    if ParkingSlot.query.filter_by(slot_code=slot_code).first():
        return None, f"Slot code '{slot_code}' already exists."

    slot = ParkingSlot(
        parking_area_id=area.id,
        slot_code=slot_code,
        floor_level=payload.get("floor_level", "Level 1"),
        zone=payload.get("zone", "Zone A"),
        slot_type=payload.get("slot_type", "standard"),
        status=payload.get("status", "available"),
        is_active=bool(payload.get("is_active", True)),
    )
    db.session.add(slot)
    db.session.flush()
    area.total_slots = ParkingSlot.query.filter(
        ParkingSlot.parking_area_id == area.id, ParkingSlot.deleted_at.is_(None)
    ).count()
    log_audit(actor, "CREATE_PARKING_SLOT", "parking_slot", slot.id, f"Created {slot.slot_code}")
    db.session.commit()
    return slot, None


def update_parking_slot(slot: ParkingSlot, payload: dict, actor):
    old_status = slot.status
    for field in ["floor_level", "zone", "slot_type", "status", "is_active"]:
        if field in payload:
            setattr(slot, field, payload[field])
    if slot.status != old_status:
        slot.last_status_changed_at = utc_now()
    log_audit(
        actor,
        "UPDATE_PARKING_SLOT",
        "parking_slot",
        slot.id,
        f"Updated {slot.slot_code} (status: {old_status} -> {slot.status})",
    )
    db.session.commit()
    return slot
