from datetime import datetime, timezone
from flask import Blueprint, request
from app.extensions import db
from app.models.reservation import Reservation, ReservationStatusHistory
from app.services import reservation_service
from app.middleware.auth_middleware import jwt_required_user, get_current_user
from app.middleware.role_middleware import roles_required, operator_has_area_access
from app.utils.responses import success_response, error_response

reservations_bp = Blueprint("reservations", __name__, url_prefix="/api/reservations")


@reservations_bp.post("")
@jwt_required_user
def create_reservation():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    reservation, err, status_code = reservation_service.create_reservation(user, data)
    if err:
        return error_response(err, status_code=status_code)
    return success_response(
        "Reservation confirmed successfully.",
        data={
            "reservation": reservation.to_dict(include_history=True, include_aadhaar=False),
            "email_delivery": getattr(reservation, "_email_delivery", None),
        },
        status_code=status_code,
    )


@reservations_bp.get("")
@jwt_required_user
def list_reservations():
    reservation_service.expire_stale_reservations()
    user = get_current_user()
    status = request.args.get("status")
    search = (request.args.get("search") or "").strip()
    area_id = request.args.get("area_id", type=int)
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))

    query = Reservation.query
    if user.role == "driver":
        query = query.filter(Reservation.user_id == user.id)
    elif user.role == "operator":
        assigned_ids = [a.id for a in user.assigned_areas if a.deleted_at is None]
        query = (
            query.filter(Reservation.parking_area_id.in_(assigned_ids))
            if assigned_ids
            else query.filter(False)
        )

    if area_id:
        query = query.filter(Reservation.parking_area_id == area_id)
    if status:
        query = query.filter(Reservation.status == status.lower())
    if search:
        term = f"%{search}%"
        query = query.filter(
            db.or_(
                Reservation.reservation_code.ilike(term),
                Reservation.vehicle_number.ilike(term),
            )
        )

    pagination = query.order_by(Reservation.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    is_authorized = user.role in ("admin", "operator")
    return success_response(
        "Reservations retrieved successfully.",
        data={
            "reservations": [
                r.to_dict(include_aadhaar=is_authorized) for r in pagination.items
            ],
            "total": pagination.total,
            "page": page,
            "per_page": per_page,
            "pages": pagination.pages,
        },
    )


@reservations_bp.get("/history")
@jwt_required_user
def reservation_history():
    user = get_current_user()
    query = Reservation.query
    if user.role == "driver":
        query = query.filter(Reservation.user_id == user.id)
    elif user.role == "operator":
        assigned_ids = [a.id for a in user.assigned_areas if a.deleted_at is None]
        query = (
            query.filter(Reservation.parking_area_id.in_(assigned_ids))
            if assigned_ids
            else query.filter(False)
        )

    items = query.order_by(Reservation.created_at.desc()).limit(100).all()
    is_authorized = user.role in ("admin", "operator")
    return success_response(
        "Reservation history retrieved.",
        data={
            "reservations": [
                r.to_dict(include_history=True, include_aadhaar=is_authorized)
                for r in items
            ]
        },
    )


@reservations_bp.get("/<int:reservation_id>")
@jwt_required_user
def get_reservation(reservation_id):
    user = get_current_user()
    res = db.session.get(Reservation, reservation_id)
    if not res:
        return error_response("Reservation not found.", status_code=404)

    if user.role == "driver" and res.user_id != user.id:
        return error_response("Access forbidden.", status_code=403)
    if user.role == "operator" and not operator_has_area_access(user, res.parking_area_id):
        return error_response("Access forbidden.", status_code=403)

    is_authorized = user.role in ("admin", "operator")
    return success_response(
        "Reservation details retrieved.",
        data={"reservation": res.to_dict(include_history=True, include_aadhaar=is_authorized)},
    )


@reservations_bp.post("/<int:reservation_id>/cancel")
@jwt_required_user
def cancel_reservation(reservation_id):
    user = get_current_user()
    res = db.session.get(Reservation, reservation_id)
    if not res:
        return error_response("Reservation not found.", status_code=404)

    if user.role == "driver" and res.user_id != user.id:
        return error_response("You can only cancel your own reservations.", status_code=403)
    if user.role == "operator" and not operator_has_area_access(user, res.parking_area_id):
        return error_response("Access forbidden.", status_code=403)

    data = request.get_json(silent=True) or {}
    updated, err, status_code = reservation_service.cancel_reservation(
        res, user, reason=data.get("reason")
    )
    if err:
        return error_response(err, status_code=status_code)
    is_authorized = user.role in ("admin", "operator")
    return success_response(
        "Reservation cancelled successfully.",
        data={
            "reservation": updated.to_dict(
                include_history=True, include_aadhaar=is_authorized
            ),
            "email_delivery": getattr(updated, "_email_delivery", None),
        },
    )


@reservations_bp.post("/<int:reservation_id>/check-in")
@roles_required("admin", "operator")
def check_in_reservation(reservation_id):
    user = get_current_user()
    res = db.session.get(Reservation, reservation_id)
    if not res:
        return error_response("Reservation not found.", status_code=404)
    if not operator_has_area_access(user, res.parking_area_id):
        return error_response("Access forbidden.", status_code=403)
    if res.status not in ("confirmed", "pending"):
        return error_response("Only confirmed or pending reservations can be checked in.", status_code=400)

    now = datetime.now(timezone.utc)
    prev = res.status
    res.status = "active"
    res.checked_in_at = now
    if res.slot:
        res.slot.status = "occupied"
        res.slot.last_status_changed_at = now
    db.session.add(
        ReservationStatusHistory(
            reservation_id=res.id,
            previous_status=prev,
            new_status="active",
            changed_by=user.id,
            reason="Vehicle checked in at parking facility.",
        )
    )
    db.session.commit()
    return success_response(
        "Driver checked in.", data={"reservation": res.to_dict(include_aadhaar=True)}
    )


@reservations_bp.post("/<int:reservation_id>/complete")
@roles_required("admin", "operator")
def complete_reservation(reservation_id):
    user = get_current_user()
    res = db.session.get(Reservation, reservation_id)
    if not res:
        return error_response("Reservation not found.", status_code=404)
    if not operator_has_area_access(user, res.parking_area_id):
        return error_response("Access forbidden.", status_code=403)
    if res.status not in ("active", "confirmed"):
        return error_response("Only active or confirmed reservations can be completed.", status_code=400)

    now = datetime.now(timezone.utc)
    prev = res.status
    res.status = "completed"
    res.completed_at = now
    if res.slot and res.slot.status in ("occupied", "reserved"):
        res.slot.status = "available"
        res.slot.last_status_changed_at = now
    db.session.add(
        ReservationStatusHistory(
            reservation_id=res.id,
            previous_status=prev,
            new_status="completed",
            changed_by=user.id,
            reason="Parking session completed.",
        )
    )
    db.session.commit()
    return success_response(
        "Reservation marked completed.",
        data={"reservation": res.to_dict(include_aadhaar=True)},
    )
