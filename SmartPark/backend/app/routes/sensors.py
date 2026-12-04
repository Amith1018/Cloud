from flask import Blueprint, request
from app.extensions import db
from app.models.sensor import Sensor
from app.models.sensor_event import SensorEvent
from app.models.parking_slot import ParkingSlot
from app.services import sensor_service
from app.middleware.auth_middleware import get_current_user
from app.middleware.role_middleware import roles_required, operator_has_area_access
from app.utils.responses import success_response, error_response
from app.utils.audit import log_audit

sensors_bp = Blueprint("sensors", __name__, url_prefix="/api/sensors")


@sensors_bp.post("/events")
def ingest_event():
    payload = request.get_json(silent=True) or {}
    auth_header = request.headers.get("Authorization", "")
    bearer_key = auth_header[7:].strip() if auth_header.startswith("Bearer ") else ""
    sensor_key = request.headers.get("X-Sensor-Key") or bearer_key or payload.get("api_key", "")
    global_secret = request.headers.get("X-Sensor-Secret") or ""

    result, err, status_code = sensor_service.process_sensor_event(
        payload, auth_sensor_key=sensor_key, global_secret=global_secret
    )
    if err:
        return error_response(err, status_code=status_code)
    return success_response("Sensor event processed.", data=result, status_code=status_code)


@sensors_bp.get("")
@sensors_bp.get("/")
@roles_required("admin", "operator")
def list_sensors():
    sensor_service.refresh_offline_sensors()
    user = get_current_user()
    area_id = request.args.get("area_id", type=int)
    status = request.args.get("status")

    query = Sensor.query.filter(Sensor.deleted_at.is_(None))
    if user.role == "operator":
        assigned_ids = [a.id for a in user.assigned_areas if a.deleted_at is None]
        if not assigned_ids:
            return success_response("Sensors retrieved.", data={"sensors": [], "count": 0})
        query = query.filter(Sensor.parking_area_id.in_(assigned_ids))
    if area_id:
        query = query.filter(Sensor.parking_area_id == area_id)
    if status:
        query = query.filter(Sensor.status == status)

    sensors = [s.to_dict() for s in query.order_by(Sensor.sensor_id.asc()).all()]
    return success_response(
        "Sensors retrieved successfully.", data={"sensors": sensors, "count": len(sensors)}
    )


@sensors_bp.get("/status")
@roles_required("admin", "operator")
def sensors_status():
    sensor_service.refresh_offline_sensors()
    user = get_current_user()
    query = Sensor.query.filter(Sensor.deleted_at.is_(None))
    if user.role == "operator":
        assigned_ids = [a.id for a in user.assigned_areas if a.deleted_at is None]
        query = query.filter(Sensor.parking_area_id.in_(assigned_ids)) if assigned_ids else query.filter(False)

    sensors = query.all()
    summary = {
        "total": len(sensors),
        "online": sum(1 for s in sensors if s.status == "online"),
        "offline": sum(1 for s in sensors if s.status == "offline"),
        "error": sum(1 for s in sensors if s.status == "error"),
        "maintenance": sum(1 for s in sensors if s.status == "maintenance"),
        "total_duplicates": sum(s.duplicate_count for s in sensors),
        "total_errors": sum(s.error_count for s in sensors),
    }
    return success_response(
        "Sensor status summary retrieved.",
        data={"summary": summary, "sensors": [s.to_dict() for s in sensors]},
    )


@sensors_bp.get("/<int:sensor_db_id>")
@roles_required("admin", "operator")
def get_sensor(sensor_db_id):
    sensor = db.session.get(Sensor, sensor_db_id)
    if not sensor or sensor.deleted_at is not None:
        return error_response("Sensor not found.", status_code=404)
    user = get_current_user()
    if user.role == "operator" and not operator_has_area_access(user, sensor.parking_area_id):
        return error_response("Access forbidden for this sensor's parking area.", status_code=403)
    return success_response("Sensor retrieved.", data={"sensor": sensor.to_dict()})


@sensors_bp.get("/<sensor_ident>/history")
@roles_required("admin", "operator")
def get_sensor_history(sensor_ident):
    user = get_current_user()
    sensor = None
    if str(sensor_ident).isdigit():
        sensor = db.session.get(Sensor, int(sensor_ident))
    if not sensor:
        sensor = Sensor.query.filter_by(sensor_id=str(sensor_ident).upper(), deleted_at=None).first()
    if not sensor or sensor.deleted_at is not None:
        return error_response("Sensor not found.", status_code=404)

    if user.role == "operator" and not operator_has_area_access(user, sensor.parking_area_id):
        return error_response("Access forbidden for this sensor.", status_code=403)

    limit = min(200, max(1, int(request.args.get("limit", 50))))
    events = (
        SensorEvent.query.filter_by(sensor_id=sensor.id)
        .order_by(SensorEvent.created_at.desc())
        .limit(limit)
        .all()
    )
    return success_response(
        "Sensor event history retrieved.",
        data={"sensor": sensor.to_dict(), "events": [e.to_dict() for e in events]},
    )


@sensors_bp.post("/register")
@roles_required("admin")
def register_sensor():
    data = request.get_json(silent=True) or {}
    if not data.get("sensor_id"):
        return error_response("sensor_id is required.", status_code=400)

    sensor, raw_key, err = sensor_service.register_sensor(data, get_current_user())
    if err:
        return error_response(err, status_code=409)
    return success_response(
        "Sensor registered successfully. Store the API key securely; it will not be displayed again.",
        data={"sensor": sensor.to_dict(), "api_key": raw_key},
        status_code=201,
    )


@sensors_bp.put("/<int:sensor_db_id>")
@roles_required("admin", "operator")
def update_sensor(sensor_db_id):
    sensor = db.session.get(Sensor, sensor_db_id)
    if not sensor or sensor.deleted_at is not None:
        return error_response("Sensor not found.", status_code=404)

    user = get_current_user()
    if user.role == "operator" and not operator_has_area_access(user, sensor.parking_area_id):
        return error_response("Access forbidden.", status_code=403)

    data = request.get_json(silent=True) or {}
    if "slot_id" in data and user.role == "admin":
        new_slot_id = data["slot_id"]
        if new_slot_id is None:
            sensor.slot_id = None
        else:
            slot = db.session.get(ParkingSlot, int(new_slot_id))
            if not slot or slot.deleted_at is not None:
                return error_response("Target slot not found.", status_code=404)
            if slot.sensor and slot.sensor.id != sensor.id:
                return error_response("Slot already assigned to another sensor.", status_code=409)
            sensor.slot_id = slot.id
            sensor.parking_area_id = slot.parking_area_id

    if "status" in data and data["status"] in ("online", "offline", "error", "maintenance"):
        sensor.status = data["status"]

    log_audit(user, "UPDATE_SENSOR", "sensor", sensor.id, f"Updated {sensor.sensor_id}")
    db.session.commit()
    return success_response("Sensor updated.", data={"sensor": sensor.to_dict()})
