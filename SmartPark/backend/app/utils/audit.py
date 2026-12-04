from flask import request
from app.extensions import db
from app.models.notification import AuditLog


def log_audit(actor, action: str, entity_type: str, entity_id=None, details: str = None):
    try:
        ip_addr = request.headers.get("X-Forwarded-For", request.remote_addr)
    except RuntimeError:
        ip_addr = None
    entry = AuditLog(
        actor_id=actor.id if actor else None,
        actor_email=actor.email if actor else None,
        actor_role=actor.role if actor else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        details=details,
        ip_address=ip_addr.split(",")[0].strip() if ip_addr else None,
    )
    db.session.add(entry)
    return entry
