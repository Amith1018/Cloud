from flask import Blueprint, request
from app.extensions import db
from app.models.user import User, UserProfile
from app.models.parking_area import ParkingArea
from app.middleware.auth_middleware import jwt_required_user, get_current_user
from app.middleware.role_middleware import roles_required
from app.utils.responses import success_response, error_response
from app.utils.validators import (
    validate_email,
    validate_phone,
    validate_password_strength,
    sanitize_text,
)
from app.utils.audit import log_audit

users_bp = Blueprint("users", __name__, url_prefix="/api/users")


@users_bp.get("/profile")
@jwt_required_user
def get_profile():
    user = get_current_user()
    return success_response(
        "Profile retrieved successfully.",
        data={"user": user.to_dict(include_profile=True)},
    )


@users_bp.put("/profile")
@jwt_required_user
def update_profile():
    user = get_current_user()
    data = request.get_json(silent=True) or {}

    if "full_name" in data:
        full_name = sanitize_text(data["full_name"], 120)
        if len(full_name) < 2:
            return error_response("Full name must be at least 2 characters.", status_code=400)
        user.full_name = full_name

    if "phone" in data:
        phone = str(data["phone"] or "").strip()
        if phone and not validate_phone(phone):
            return error_response("Invalid phone number format.", status_code=400)
        user.phone = phone or None

    profile = user.profile
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.session.add(profile)

    for field in ["vehicle_number", "vehicle_type", "address", "city"]:
        if field in data:
            val = sanitize_text(data[field], 255)
            setattr(profile, field, val.upper() if field == "vehicle_number" else val)

    for bool_field in ["email_notifications", "reminder_notifications"]:
        if bool_field in data:
            setattr(profile, bool_field, bool(data[bool_field]))

    db.session.commit()
    return success_response(
        "Profile updated successfully.",
        data={"user": user.to_dict(include_profile=True)},
    )


@users_bp.put("/change-password")
@jwt_required_user
def change_password():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if not user.check_password(current_password):
        return error_response("Current password is incorrect.", status_code=400)

    ok, msg = validate_password_strength(new_password)
    if not ok:
        return error_response(msg, status_code=400)

    user.set_password(new_password)
    log_audit(user, "CHANGE_PASSWORD", "user", user.id, "User changed password")
    db.session.commit()
    return success_response("Password updated successfully.")


# ---------------- Admin User Management ----------------

@users_bp.get("")
@roles_required("admin")
def list_users():
    role = (request.args.get("role") or "").strip().lower()
    search = (request.args.get("search") or "").strip()
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))

    query = User.query.filter(User.deleted_at.is_(None))
    if role in ("admin", "operator", "driver"):
        query = query.filter(User.role == role)
    if search:
        term = f"%{search}%"
        query = query.filter(db.or_(User.full_name.ilike(term), User.email.ilike(term)))

    pagination = query.order_by(User.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return success_response(
        "Users retrieved successfully.",
        data={
            "users": [u.to_dict(include_profile=True) for u in pagination.items],
            "total": pagination.total,
            "page": page,
            "per_page": per_page,
            "pages": pagination.pages,
        },
    )


@users_bp.post("")
@roles_required("admin")
def create_user_by_admin():
    actor = get_current_user()
    data = request.get_json(silent=True) or {}

    full_name = sanitize_text(data.get("full_name", ""), 120)
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    role = (data.get("role") or "operator").strip().lower()
    area_ids = data.get("area_ids") or []

    if len(full_name) < 2:
        return error_response("Full name must be at least 2 characters.", status_code=400)
    if not validate_email(email):
        return error_response("Please provide a valid email address.", status_code=400)
    if phone and not validate_phone(phone):
        return error_response("Invalid phone number format.", status_code=400)
    if role not in ("admin", "operator", "driver"):
        return error_response("Invalid role. Must be admin, operator, or driver.", status_code=400)

    ok_pw, pw_msg = validate_password_strength(password)
    if not ok_pw:
        return error_response(pw_msg, status_code=400)

    if User.query.filter_by(email=email).first():
        return error_response("An account with this email already exists.", status_code=409)

    new_user = User(
        full_name=full_name,
        email=email,
        phone=phone or None,
        role=role,
        is_verified=True,
        is_active=True,
        is_demo=False,
    )
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.flush()

    db.session.add(UserProfile(user_id=new_user.id))

    if role == "operator" and area_ids:
        areas = ParkingArea.query.filter(
            ParkingArea.id.in_(area_ids), ParkingArea.deleted_at.is_(None)
        ).all()
        new_user.assigned_areas = areas

    log_audit(
        actor,
        "CREATE_USER",
        "user",
        new_user.id,
        f"Admin created {role} account {new_user.email}",
    )
    db.session.commit()
    return success_response(
        f"{role.capitalize()} account created successfully.",
        data={"user": new_user.to_dict(include_profile=True)},
        status_code=201,
    )


@users_bp.put("/<int:user_id>/status")
@roles_required("admin")
def toggle_user_status(user_id):
    actor = get_current_user()
    target = db.session.get(User, user_id)
    if not target or target.deleted_at is not None:
        return error_response("User not found.", status_code=404)
    if target.id == actor.id:
        return error_response("You cannot deactivate your own admin account.", status_code=400)

    data = request.get_json(silent=True) or {}
    is_active = bool(data.get("is_active", not target.is_active))
    target.is_active = is_active
    log_audit(
        actor,
        "UPDATE_USER_STATUS",
        "user",
        target.id,
        f"Set is_active={is_active} for {target.email}",
    )
    db.session.commit()
    return success_response("User status updated.", data={"user": target.to_dict()})


@users_bp.put("/<int:user_id>/role")
@roles_required("admin")
def update_user_role(user_id):
    actor = get_current_user()
    target = db.session.get(User, user_id)
    if not target or target.deleted_at is not None:
        return error_response("User not found.", status_code=404)
    if target.id == actor.id:
        return error_response("You cannot change your own role.", status_code=400)

    data = request.get_json(silent=True) or {}
    new_role = (data.get("role") or "").strip().lower()
    if new_role not in ("admin", "operator", "driver"):
        return error_response("Invalid role. Must be admin, operator, or driver.", status_code=400)

    old_role = target.role
    target.role = new_role
    log_audit(
        actor,
        "UPDATE_USER_ROLE",
        "user",
        target.id,
        f"Changed role {old_role} -> {new_role} for {target.email}",
    )
    db.session.commit()
    return success_response("User role updated.", data={"user": target.to_dict()})


@users_bp.put("/<int:user_id>/areas")
@roles_required("admin")
def assign_operator_areas(user_id):
    actor = get_current_user()
    target = db.session.get(User, user_id)
    if not target or target.deleted_at is not None:
        return error_response("User not found.", status_code=404)
    if target.role != "operator":
        return error_response("Area assignments are only applicable to operator accounts.", status_code=400)

    data = request.get_json(silent=True) or {}
    area_ids = data.get("area_ids") or []
    areas = ParkingArea.query.filter(
        ParkingArea.id.in_(area_ids), ParkingArea.deleted_at.is_(None)
    ).all()
    target.assigned_areas = areas
    log_audit(
        actor,
        "ASSIGN_OPERATOR_AREAS",
        "user",
        target.id,
        f"Assigned areas {[a.id for a in areas]} to {target.email}",
    )
    db.session.commit()
    return success_response("Operator parking areas updated.", data={"user": target.to_dict()})
