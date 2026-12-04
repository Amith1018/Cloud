from datetime import datetime, timezone
from flask import Blueprint, request
from app.extensions import db
from app.models.notification import Notification
from app.middleware.auth_middleware import jwt_required_user, get_current_user
from app.utils.responses import success_response, error_response

notifications_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notifications_bp.get("")
@jwt_required_user
def list_notifications():
    user = get_current_user()
    unread_only = request.args.get("unread_only", "false").lower() == "true"
    limit = min(100, max(1, int(request.args.get("limit", 30))))

    query = Notification.query.filter_by(user_id=user.id)
    if unread_only:
        query = query.filter_by(is_read=False)

    items = query.order_by(Notification.created_at.desc()).limit(limit).all()
    unread_count = Notification.query.filter_by(user_id=user.id, is_read=False).count()
    return success_response(
        "Notifications retrieved.",
        data={
            "notifications": [n.to_dict() for n in items],
            "unread_count": unread_count,
        },
    )


@notifications_bp.put("/<int:notification_id>/read")
@jwt_required_user
def mark_read(notification_id):
    user = get_current_user()
    notif = db.session.get(Notification, notification_id)
    if not notif or notif.user_id != user.id:
        return error_response("Notification not found.", status_code=404)
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.session.commit()
    return success_response("Notification marked as read.", data={"notification": notif.to_dict()})


@notifications_bp.put("/read-all")
@jwt_required_user
def mark_all_read():
    user = get_current_user()
    now = datetime.now(timezone.utc)
    Notification.query.filter_by(user_id=user.id, is_read=False).update(
        {"is_read": True, "read_at": now}
    )
    db.session.commit()
    return success_response("All notifications marked as read.")
