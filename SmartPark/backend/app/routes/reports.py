import csv
import io
from flask import Blueprint, request, Response
from app.services import analytics_service
from app.middleware.role_middleware import roles_required, operator_has_area_access
from app.middleware.auth_middleware import get_current_user
from app.utils.responses import success_response, error_response

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@analytics_bp.get("/occupancy")
@roles_required("admin", "operator")
def occupancy_report():
    days = min(90, max(1, int(request.args.get("days", 7))))
    area_id = request.args.get("area_id", type=int)
    user = get_current_user()
    if area_id and user.role == "operator" and not operator_has_area_access(user, area_id):
        return error_response("Access forbidden for this parking area.", status_code=403)

    data = analytics_service.get_occupancy_analytics(days=days, area_id=area_id)
    return success_response("Occupancy analytics retrieved.", data=data)


@analytics_bp.get("/peak-hours")
@roles_required("admin", "operator")
def peak_hours_report():
    days = min(90, max(1, int(request.args.get("days", 14))))
    area_id = request.args.get("area_id", type=int)
    user = get_current_user()
    if area_id and user.role == "operator" and not operator_has_area_access(user, area_id):
        return error_response("Access forbidden for this parking area.", status_code=403)

    series = analytics_service.get_peak_hours_analytics(days=days, area_id=area_id)
    return success_response("Peak hours analytics retrieved.", data={"hourly": series})


@analytics_bp.get("/parking-usage")
@roles_required("admin", "operator")
def parking_usage_report():
    user = get_current_user()
    usage = analytics_service.get_parking_usage_analytics()
    if user.role == "operator":
        allowed = {a.id for a in user.assigned_areas if a.deleted_at is None}
        usage = [u for u in usage if u["area_id"] in allowed]
    sensor_reliability = analytics_service.get_sensor_reliability_analytics()
    return success_response(
        "Parking usage analytics retrieved.",
        data={"areas": usage, "sensor_reliability": sensor_reliability},
    )


@analytics_bp.get("/export")
@roles_required("admin", "operator")
def export_csv():
    user = get_current_user()
    usage = analytics_service.get_parking_usage_analytics()
    if user.role == "operator":
        allowed = {a.id for a in user.assigned_areas if a.deleted_at is None}
        usage = [u for u in usage if u["area_id"] in allowed]

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Area Code",
            "Parking Area Name",
            "City",
            "Total Slots",
            "Available Slots",
            "Occupied Slots",
            "Reserved Slots",
            "Utilization %",
            "Total Reservations",
            "Active Reservations",
        ]
    )
    for row in usage:
        writer.writerow(
            [
                row["code"],
                row["name"],
                row["city"],
                row["total_slots"],
                row["available_slots"],
                row["occupied_slots"],
                row["reserved_slots"],
                row["utilization_percentage"],
                row["total_reservations"],
                row["active_reservations"],
            ]
        )

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=smartpark_occupancy_report.csv"},
    )
