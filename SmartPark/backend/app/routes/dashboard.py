from datetime import datetime, timezone
from flask import Blueprint, request, current_app
from app.extensions import db
from app.models.user import User
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.models.sensor import Sensor
from app.models.sensor_event import SensorEvent
from app.models.reservation import Reservation
from app.models.notification import AuditLog, SystemSetting
from app.services.sensor_service import refresh_offline_sensors
from app.services.reservation_service import expire_stale_reservations
from app.middleware.auth_middleware import get_current_user
from app.middleware.role_middleware import roles_required
from app.utils.responses import success_response
from app.utils.audit import log_audit

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.get("/admin")
@roles_required("admin")
def admin_dashboard():
    expire_stale_reservations()
    refresh_offline_sensors()

    total_users = User.query.filter(User.deleted_at.is_(None)).count()
    total_areas = ParkingArea.query.filter(ParkingArea.deleted_at.is_(None)).count()
    slots = ParkingSlot.query.filter(ParkingSlot.deleted_at.is_(None)).all()
    sensors = Sensor.query.filter(Sensor.deleted_at.is_(None)).all()
    active_reservations = Reservation.query.filter(
        Reservation.status.in_(["pending", "confirmed", "active"])
    ).count()

    recent_events = (
        SensorEvent.query.order_by(SensorEvent.created_at.desc()).limit(10).all()
    )
    recent_reservations = (
        Reservation.query.order_by(Reservation.created_at.desc()).limit(8).all()
    )

    stats = {
        "total_users": total_users,
        "total_parking_areas": total_areas,
        "total_slots": len(slots),
        "available_slots": sum(1 for s in slots if s.status == "available"),
        "occupied_slots": sum(1 for s in slots if s.status == "occupied"),
        "reserved_slots": sum(1 for s in slots if s.status == "reserved"),
        "maintenance_slots": sum(1 for s in slots if s.status == "maintenance"),
        "active_reservations": active_reservations,
        "total_sensors": len(sensors),
        "active_sensors": sum(1 for s in sensors if s.status == "online"),
        "offline_sensors": sum(1 for s in sensors if s.status in ("offline", "error")),
    }
    return success_response(
        "Admin dashboard metrics retrieved.",
        data={
            "stats": stats,
            "recent_events": [e.to_dict() for e in recent_events],
            "recent_reservations": [r.to_dict(include_aadhaar=True) for r in recent_reservations],
        },
    )


@dashboard_bp.get("/driver")
@roles_required("driver", "admin", "operator")
def driver_dashboard():
    expire_stale_reservations()
    user = get_current_user()
    all_res = (
        Reservation.query.filter_by(user_id=user.id)
        .order_by(Reservation.created_at.desc())
        .all()
    )
    now = datetime.now(timezone.utc)
    upcoming = [
        r.to_dict()
        for r in all_res
        if r.status in ("confirmed", "pending", "active")
    ]
    recent_activity = [r.to_dict() for r in all_res[:8]]
    stats = {
        "total_reservations": len(all_res),
        "active_reservations": sum(
            1 for r in all_res if r.status in ("pending", "confirmed", "active")
        ),
        "completed_reservations": sum(1 for r in all_res if r.status == "completed"),
        "cancelled_reservations": sum(
            1 for r in all_res if r.status in ("cancelled", "expired")
        ),
    }
    return success_response(
        "Driver dashboard retrieved.",
        data={
            "stats": stats,
            "upcoming_bookings": upcoming,
            "recent_activity": recent_activity,
            "server_time": now.isoformat(),
        },
    )


@dashboard_bp.get("/operator")
@roles_required("operator", "admin")
def operator_dashboard():
    expire_stale_reservations()
    refresh_offline_sensors()
    user = get_current_user()

    if user.role == "admin":
        areas = ParkingArea.query.filter(ParkingArea.deleted_at.is_(None)).all()
    else:
        areas = [a for a in user.assigned_areas if a.deleted_at is None]

    area_ids = [a.id for a in areas]
    slots = (
        ParkingSlot.query.filter(
            ParkingSlot.parking_area_id.in_(area_ids), ParkingSlot.deleted_at.is_(None)
        ).all()
        if area_ids
        else []
    )
    sensors = (
        Sensor.query.filter(
            Sensor.parking_area_id.in_(area_ids), Sensor.deleted_at.is_(None)
        ).all()
        if area_ids
        else []
    )
    reservations = (
        Reservation.query.filter(
            Reservation.parking_area_id.in_(area_ids),
            Reservation.status.in_(["pending", "confirmed", "active"]),
        )
        .order_by(Reservation.start_time.asc())
        .limit(20)
        .all()
        if area_ids
        else []
    )

    stats = {
        "assigned_areas": len(areas),
        "total_slots": len(slots),
        "available_slots": sum(1 for s in slots if s.status == "available"),
        "occupied_slots": sum(1 for s in slots if s.status == "occupied"),
        "reserved_slots": sum(1 for s in slots if s.status == "reserved"),
        "maintenance_slots": sum(1 for s in slots if s.status == "maintenance"),
        "online_sensors": sum(1 for s in sensors if s.status == "online"),
        "alert_sensors": sum(1 for s in sensors if s.status in ("offline", "error")),
        "active_reservations": len(reservations),
    }

    return success_response(
        "Operator dashboard retrieved.",
        data={
            "stats": stats,
            "areas": [a.to_dict(include_slots=True) for a in areas],
            "sensors": [s.to_dict() for s in sensors],
            "active_reservations": [r.to_dict(include_aadhaar=True) for r in reservations],
        },
    )


@dashboard_bp.get("/settings")
@roles_required("admin")
def get_system_settings():
    settings = {s.setting_key: s.setting_value for s in SystemSetting.query.all()}
    defaults = {
        "platform_name": "SmartPark",
        "primary_region": current_app.config.get("AWS_REGION", "ap-southeast-1"),
        "dr_region": "ap-south-1",
        "poll_interval_ms": str(current_app.config.get("PARKING_POLL_INTERVAL", 5000)),
        "reservation_expiry_minutes": str(current_app.config.get("RESERVATION_EXPIRY_MINUTES", 15)),
        "email_alerts_enabled": "true",
        "smtp_configured": str(
            bool(current_app.config.get("SMTP_USERNAME") and current_app.config.get("SMTP_PASSWORD"))
        ).lower(),
    }
    merged = {**defaults, **settings}
    audit_logs = [
        a.to_dict() for a in AuditLog.query.order_by(AuditLog.created_at.desc()).limit(25).all()
    ]
    return success_response(
        "System settings retrieved.",
        data={"settings": merged, "audit_logs": audit_logs},
    )


@dashboard_bp.put("/settings")
@roles_required("admin")
def update_system_settings():
    actor = get_current_user()
    data = request.get_json(silent=True) or {}
    for key, val in data.items():
        if key in ("smtp_configured",):
            continue
        setting = SystemSetting.query.filter_by(setting_key=str(key)).first()
        if not setting:
            setting = SystemSetting(
                setting_key=str(key),
                setting_value=str(val),
                updated_by=actor.id,
            )
            db.session.add(setting)
        else:
            setting.setting_value = str(val)
            setting.updated_by = actor.id

    log_audit(actor, "UPDATE_SYSTEM_SETTINGS", "system_setting", None, f"Updated keys: {list(data.keys())}")
    db.session.commit()
    return success_response("System settings saved.")
