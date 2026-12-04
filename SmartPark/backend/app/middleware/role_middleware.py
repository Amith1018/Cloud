from functools import wraps
from flask import g
from app.middleware.auth_middleware import jwt_required_user
from app.utils.responses import error_response


def roles_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        @jwt_required_user
        def wrapper(*args, **kwargs):
            user = getattr(g, "current_user", None)
            if not user or user.role not in allowed_roles:
                return error_response(
                    "You do not have permission to access this resource.",
                    status_code=403,
                )
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def operator_has_area_access(user, area_id: int) -> bool:
    if not user:
        return False
    if user.role == "admin":
        return True
    if user.role == "operator":
        return any(area.id == area_id and area.deleted_at is None for area in user.assigned_areas)
    return False
