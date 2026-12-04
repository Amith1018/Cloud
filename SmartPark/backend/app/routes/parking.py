from flask import Blueprint, request
from app.extensions import db
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.services import parking_service
from app.services.reservation_service import expire_stale_reservations
from app.services.sensor_service import refresh_offline_sensors
from app.middleware.auth_middleware import get_current_user
from app.middleware.role_middleware import roles_required, operator_has_area_access
from app.utils.responses import success_response, error_response

parking_bp = Blueprint("parking", __name__, url_prefix="/api/parking")


@parking_bp.get("/areas")
def get_areas():
    expire_stale_reservations()
    search = request.args.get("search")
    city = request.args.get("city")
    parking_type = request.args.get("parking_type")
    only_available = request.args.get("only_available", "false").lower() == "true"
    include_inactive = request.args.get("include_inactive", "false").lower() == "true"
    sort_by = request.args.get("sort_by", "name")
    min_available = request.args.get("min_available", type=int)
    min_price = request.args.get("min_price", type=float)
    max_price = request.args.get("max_price", type=float)

    areas = parking_service.list_parking_areas(
        search=search,
        city=city,
        parking_type=parking_type,
        min_available=min_available,
        min_price=min_price,
        max_price=max_price,
        only_available=only_available,
        sort_by=sort_by,
        include_inactive=include_inactive,
    )
    return success_response(
        "Parking areas retrieved successfully.",
        data={"areas": areas, "count": len(areas)},
    )


@parking_bp.get("/areas/<int:area_id>")
def get_area_detail(area_id):
    expire_stale_reservations()
    area = db.session.get(ParkingArea, area_id)
    if not area or area.deleted_at is not None:
        return error_response("Parking area not found.", status_code=404)
    return success_response(
        "Parking area retrieved successfully.",
        data={"area": area.to_dict(include_slots=True)},
    )


@parking_bp.post("/areas")
@roles_required("admin")
def create_area():
    data = request.get_json(silent=True) or {}
    required = ["code", "name", "address", "city"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return error_response(
            f"Missing required fields: {', '.join(missing)}", status_code=400
        )
    area, err = parking_service.create_parking_area(data, get_current_user())
    if err:
        return error_response(err, status_code=409)
    return success_response(
        "Parking area created successfully.",
        data={"area": area.to_dict()},
        status_code=201,
    )


@parking_bp.put("/areas/<int:area_id>")
@roles_required("admin")
def update_area(area_id):
    area = db.session.get(ParkingArea, area_id)
    if not area or area.deleted_at is not None:
        return error_response("Parking area not found.", status_code=404)
    data = request.get_json(silent=True) or {}
    updated = parking_service.update_parking_area(area, data, get_current_user())
    return success_response(
        "Parking area updated successfully.", data={"area": updated.to_dict()}
    )


@parking_bp.delete("/areas/<int:area_id>")
@roles_required("admin")
def delete_area(area_id):
    area = db.session.get(ParkingArea, area_id)
    if not area or area.deleted_at is not None:
        return error_response("Parking area not found.", status_code=404)
    ok, err = parking_service.delete_parking_area(area, get_current_user())
    if not ok:
        return error_response(err, status_code=409)
    return success_response("Parking area deleted successfully.")


@parking_bp.get("/availability")
def get_availability():
    expire_stale_reservations()
    refresh_offline_sensors()
    area_id = request.args.get("area_id", type=int)

    if area_id:
        area = db.session.get(ParkingArea, area_id)
        if not area or area.deleted_at is not None:
            return error_response("Parking area not found.", status_code=404)
        return success_response(
            "Live availability retrieved.",
            data={"area": area.to_dict(include_slots=True)},
        )

    areas = parking_service.list_parking_areas()
    totals = {
        "total_areas": len(areas),
        "total_slots": sum(a["total_slots"] for a in areas),
        "available_slots": sum(a["available_slots"] for a in areas),
        "occupied_slots": sum(a["occupied_slots"] for a in areas),
        "reserved_slots": sum(a["reserved_slots"] for a in areas),
        "maintenance_slots": sum(a["maintenance_slots"] for a in areas),
    }
    return success_response(
        "Live parking availability retrieved.",
        data={"summary": totals, "areas": areas},
    )


@parking_bp.get("/areas/<int:area_id>/slots")
def get_area_slots(area_id):
    area = db.session.get(ParkingArea, area_id)
    if not area or area.deleted_at is not None:
        return error_response("Parking area not found.", status_code=404)
    status_filter = request.args.get("status")
    slots_query = ParkingSlot.query.filter(
        ParkingSlot.parking_area_id == area_id, ParkingSlot.deleted_at.is_(None)
    )
    if status_filter:
        slots_query = slots_query.filter(ParkingSlot.status == status_filter)
    slots = [
        s.to_dict()
        for s in slots_query.order_by(ParkingSlot.floor_level.asc(), ParkingSlot.slot_code.asc()).all()
    ]
    return success_response(
        "Parking slots retrieved.", data={"slots": slots, "count": len(slots)}
    )


@parking_bp.post("/areas/<int:area_id>/slots")
@roles_required("admin")
def add_slot(area_id):
    area = db.session.get(ParkingArea, area_id)
    if not area or area.deleted_at is not None:
        return error_response("Parking area not found.", status_code=404)
    data = request.get_json(silent=True) or {}
    if not data.get("slot_code"):
        return error_response("slot_code is required.", status_code=400)
    slot, err = parking_service.create_parking_slot(area, data, get_current_user())
    if err:
        return error_response(err, status_code=409)
    return success_response(
        "Parking slot created successfully.",
        data={"slot": slot.to_dict()},
        status_code=201,
    )


@parking_bp.get("/slots/<int:slot_id>")
def get_slot(slot_id):
    slot = db.session.get(ParkingSlot, slot_id)
    if not slot or slot.deleted_at is not None:
        return error_response("Parking slot not found.", status_code=404)
    return success_response("Parking slot retrieved.", data={"slot": slot.to_dict()})


@parking_bp.put("/slots/<int:slot_id>")
@roles_required("admin", "operator")
def update_slot(slot_id):
    slot = db.session.get(ParkingSlot, slot_id)
    if not slot or slot.deleted_at is not None:
        return error_response("Parking slot not found.", status_code=404)

    actor = get_current_user()
    if not operator_has_area_access(actor, slot.parking_area_id):
        return error_response("You are not assigned to this parking area.", status_code=403)

    data = request.get_json(silent=True) or {}
    if "status" in data and data["status"] not in (
        "available",
        "occupied",
        "reserved",
        "maintenance",
    ):
        return error_response("Invalid slot status.", status_code=400)

    updated = parking_service.update_parking_slot(slot, data, actor)
    return success_response("Parking slot updated.", data={"slot": updated.to_dict()})


@parking_bp.delete("/slots/<int:slot_id>")
@roles_required("admin")
def delete_slot(slot_id):
    slot = db.session.get(ParkingSlot, slot_id)
    if not slot or slot.deleted_at is not None:
        return error_response("Parking slot not found.", status_code=404)
    from datetime import datetime, timezone

    slot.deleted_at = datetime.now(timezone.utc)
    slot.is_active = False
    db.session.commit()
    return success_response("Parking slot deleted successfully.")
