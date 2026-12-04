from collections import defaultdict
from datetime import datetime, timedelta, timezone
from app.models.parking_area import ParkingArea
from app.models.parking_slot import ParkingSlot
from app.models.sensor import Sensor
from app.models.sensor_event import SensorEvent
from app.models.reservation import Reservation
from app.utils.validators import ensure_utc


def utc_now():
    return datetime.now(timezone.utc)


def get_occupancy_analytics(days: int = 7, area_id: int | None = None):
    now = utc_now()
    since = now - timedelta(days=days)

    slot_query = ParkingSlot.query.filter(ParkingSlot.deleted_at.is_(None))
    if area_id:
        slot_query = slot_query.filter(ParkingSlot.parking_area_id == area_id)
    slots = slot_query.all()

    total = len(slots)
    available = sum(1 for s in slots if s.status == "available")
    occupied = sum(1 for s in slots if s.status == "occupied")
    reserved = sum(1 for s in slots if s.status == "reserved")
    maintenance = sum(1 for s in slots if s.status == "maintenance")
    utilization_pct = round(((occupied + reserved) / total) * 100, 1) if total > 0 else 0.0

    # Daily breakdown from real reservations + sensor events
    res_query = Reservation.query.filter(Reservation.created_at >= since)
    if area_id:
        res_query = res_query.filter(Reservation.parking_area_id == area_id)
    reservations = res_query.all()

    evt_query = SensorEvent.query.filter(
        SensorEvent.created_at >= since, SensorEvent.processing_status == "processed"
    )
    if area_id:
        slot_ids = [s.id for s in slots]
        if slot_ids:
            evt_query = evt_query.filter(SensorEvent.slot_id.in_(slot_ids))
        else:
            evt_query = evt_query.filter(False)
    events = evt_query.all()

    daily_map = defaultdict(lambda: {"reservations": 0, "occupied_events": 0, "available_events": 0})
    for i in range(days):
        day_str = (now - timedelta(days=(days - 1 - i))).strftime("%Y-%m-%d")
        _ = daily_map[day_str]

    for r in reservations:
        day_str = ensure_utc(r.created_at).strftime("%Y-%m-%d")
        daily_map[day_str]["reservations"] += 1

    for e in events:
        day_str = ensure_utc(e.created_at).strftime("%Y-%m-%d")
        if e.reported_status == "occupied":
            daily_map[day_str]["occupied_events"] += 1
        elif e.reported_status == "available":
            daily_map[day_str]["available_events"] += 1

    daily_series = [
        {
            "date": day,
            "reservations": counts["reservations"],
            "occupied_events": counts["occupied_events"],
            "available_events": counts["available_events"],
            "total_activity": counts["reservations"] + counts["occupied_events"],
        }
        for day, counts in sorted(daily_map.items())
    ]

    return {
        "summary": {
            "total_slots": total,
            "available_slots": available,
            "occupied_slots": occupied,
            "reserved_slots": reserved,
            "maintenance_slots": maintenance,
            "utilization_percentage": utilization_pct,
        },
        "daily_trends": daily_series,
    }


def get_peak_hours_analytics(days: int = 14, area_id: int | None = None):
    since = utc_now() - timedelta(days=days)
    res_query = Reservation.query.filter(Reservation.created_at >= since)
    if area_id:
        res_query = res_query.filter(Reservation.parking_area_id == area_id)
    reservations = res_query.all()

    evt_query = SensorEvent.query.filter(
        SensorEvent.created_at >= since,
        SensorEvent.processing_status == "processed",
        SensorEvent.reported_status == "occupied",
    )
    events = evt_query.all()

    hourly = {h: {"hour": f"{h:02d}:00", "reservations": 0, "sensor_occupancies": 0} for h in range(24)}
    for r in reservations:
        h = ensure_utc(r.start_time).hour
        hourly[h]["reservations"] += 1
    for e in events:
        h = ensure_utc(e.event_timestamp).hour
        hourly[h]["sensor_occupancies"] += 1

    series = [
        {
            **hourly[h],
            "total_demand": hourly[h]["reservations"] + hourly[h]["sensor_occupancies"],
        }
        for h in range(24)
    ]
    return series


def get_parking_usage_analytics():
    areas = ParkingArea.query.filter(ParkingArea.deleted_at.is_(None)).all()
    usage = []
    for area in areas:
        summary = area.compute_slot_summary()
        res_count = Reservation.query.filter_by(parking_area_id=area.id).count()
        active_res = Reservation.query.filter(
            Reservation.parking_area_id == area.id,
            Reservation.status.in_(["confirmed", "active"]),
        ).count()
        total = summary["total_slots"]
        used = summary["occupied_slots"] + summary["reserved_slots"]
        usage.append(
            {
                "area_id": area.id,
                "code": area.code,
                "name": area.name,
                "city": area.city,
                "total_slots": total,
                "available_slots": summary["available_slots"],
                "occupied_slots": summary["occupied_slots"],
                "reserved_slots": summary["reserved_slots"],
                "utilization_percentage": round((used / total) * 100, 1) if total > 0 else 0.0,
                "total_reservations": res_count,
                "active_reservations": active_res,
            }
        )
    usage.sort(key=lambda x: x["total_reservations"] + x["occupied_slots"], reverse=True)
    return usage


def get_sensor_reliability_analytics():
    sensors = Sensor.query.filter(Sensor.deleted_at.is_(None)).all()
    total = len(sensors)
    online = sum(1 for s in sensors if s.status == "online")
    offline = sum(1 for s in sensors if s.status == "offline")
    error = sum(1 for s in sensors if s.status == "error")
    maintenance = sum(1 for s in sensors if s.status == "maintenance")
    total_errors = sum(s.error_count for s in sensors)
    total_duplicates = sum(s.duplicate_count for s in sensors)
    total_processed = SensorEvent.query.filter_by(processing_status="processed").count()
    return {
        "total_sensors": total,
        "online": online,
        "offline": offline,
        "error": error,
        "maintenance": maintenance,
        "uptime_percentage": round((online / total) * 100, 1) if total > 0 else 100.0,
        "total_processed_events": total_processed,
        "total_error_count": total_errors,
        "total_duplicate_count": total_duplicates,
    }
