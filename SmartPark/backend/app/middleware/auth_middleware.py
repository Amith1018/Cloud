from functools import wraps
from flask import g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from app.extensions import db
from app.models.user import User
from app.utils.responses import error_response


def jwt_required_user(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        identity = get_jwt_identity()
        try:
            user_id = int(identity)
        except (TypeError, ValueError):
            return error_response("Invalid authentication token", status_code=401)
        user = db.session.get(User, user_id)
        if not user or user.deleted_at is not None:
            return error_response("Account not found", status_code=401)
        if not user.is_active:
            return error_response("Account has been deactivated. Contact administrator.", status_code=403)
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def get_current_user():
    return getattr(g, "current_user", None)
