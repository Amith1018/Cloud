from datetime import datetime, timezone
from flask import Blueprint, request
from flask_jwt_extended import (
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from app.extensions import db
from app.models.user import User
from app.services import auth_service
from app.services.email_service import send_templated_email
from app.middleware.auth_middleware import jwt_required_user, get_current_user
from app.middleware.rate_limiter import rate_limit
from app.utils.responses import success_response, error_response
from app.utils.validators import validate_email, validate_phone, validate_password_strength, sanitize_text
from app.utils.audit import log_audit

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
@rate_limit(max_requests=10, window_seconds=60, scope="auth_register")
def register():
    data = request.get_json(silent=True) or {}
    full_name = sanitize_text(data.get("full_name", ""), 120)
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""
    confirm_password = data.get("confirm_password")
    accepted_terms = data.get("accepted_terms", True)

    errors = {}
    if len(full_name) < 2:
        errors["full_name"] = "Full name must be at least 2 characters."
    if not validate_email(email):
        errors["email"] = "Please enter a valid email address."
    if phone and not validate_phone(phone):
        errors["phone"] = "Please enter a valid phone number."
    ok_pw, pw_msg = validate_password_strength(password)
    if not ok_pw:
        errors["password"] = pw_msg
    if confirm_password is not None and password != confirm_password:
        errors["confirm_password"] = "Passwords do not match."
    if not accepted_terms:
        errors["accepted_terms"] = "You must accept the terms and conditions."

    if errors:
        return error_response("Validation failed.", errors=errors, status_code=400)

    result, err = auth_service.register_user(full_name, email, phone, password)
    if err:
        return error_response(err, status_code=409)

    user = result["user"]
    otp_meta = result.get("otp_meta") or {}
    payload = {
        "user": user.to_dict(),
        "verification_required": True,
        "expires_in_minutes": otp_meta.get("expires_in_minutes", 5),
    }
    if otp_meta.get("_test_otp"):
        payload["_test_otp"] = otp_meta["_test_otp"]

    return success_response(
        "Registration successful. Please verify your email using the 6-digit OTP sent to your inbox.",
        data=payload,
        status_code=201,
    )


@auth_bp.post("/verify-email")
@rate_limit(max_requests=15, window_seconds=60, scope="auth_verify_otp")
def verify_email():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    otp_code = (data.get("otp") or "").strip()

    if not validate_email(email) or not otp_code:
        return error_response("Valid email and 6-digit OTP are required.", status_code=400)

    ok, err, _ = auth_service.verify_otp_code(email, "registration", otp_code)
    if not ok:
        return error_response(err, status_code=400)

    user = User.query.filter_by(email=email, deleted_at=None).first()
    if not user:
        return error_response("Verification failed.", status_code=400)

    user.is_verified = True
    db.session.commit()

    send_templated_email(
        recipient=user.email,
        template_name="welcome",
        context={"full_name": user.full_name},
        lambda_category="email",
    )
    tokens = auth_service.issue_tokens_for_user(user)
    return success_response(
        "Email verified successfully.",
        data={"user": user.to_dict(include_profile=True), **tokens},
    )


@auth_bp.post("/resend-otp")
@rate_limit(max_requests=6, window_seconds=60, scope="auth_resend_otp")
def resend_otp():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    purpose = (data.get("purpose") or "registration").strip()
    if purpose not in ("registration", "password_reset", "login_verification"):
        purpose = "registration"

    if not validate_email(email):
        return error_response("Please provide a valid email address.", status_code=400)

    user = User.query.filter_by(email=email, deleted_at=None).first()
    if not user:
        # Never reveal whether an email exists
        return success_response(
            "If an eligible account exists, a new verification code has been sent."
        )

    if purpose == "registration" and user.is_verified:
        return error_response("Account is already verified. Please log in.", status_code=400)

    otp_meta, err = auth_service.create_and_send_otp(user, email, purpose)
    if err:
        return error_response(err, status_code=429)

    resp_data = {"expires_in_minutes": otp_meta.get("expires_in_minutes", 5)}
    if otp_meta.get("_test_otp"):
        resp_data["_test_otp"] = otp_meta["_test_otp"]

    return success_response(
        "If an eligible account exists, a new verification code has been sent.",
        data=resp_data,
    )


@auth_bp.post("/login")
@rate_limit(max_requests=15, window_seconds=60, scope="auth_login")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not validate_email(email) or not password:
        return error_response("Email and password are required.", status_code=400)

    user = User.query.filter_by(email=email, deleted_at=None).first()
    if not user or not user.check_password(password):
        return error_response("Invalid email or password.", status_code=401)

    if not user.is_active:
        return error_response("This account is deactivated. Contact support.", status_code=403)

    if not user.is_verified:
        return error_response(
            "Please verify your email address before logging in.",
            errors={"verification_required": True, "email": user.email},
            status_code=403,
        )

    user.last_login_at = datetime.now(timezone.utc)
    log_audit(user, "LOGIN", "user", user.id, "User logged in")
    db.session.commit()

    if not user.profile or user.profile.email_notifications:
        send_templated_email(
            recipient=user.email,
            template_name="welcome",
            context={"full_name": user.full_name},
            lambda_category="email",
        )

    tokens = auth_service.issue_tokens_for_user(user)
    return success_response(
        "Login successful.",
        data={"user": user.to_dict(include_profile=True), **tokens},
    )


@auth_bp.post("/logout")
@jwt_required_user
def logout():
    jwt_data = get_jwt()
    user = get_current_user()
    auth_service.revoke_token(
        jti=jwt_data.get("jti"),
        token_type=jwt_data.get("type", "access"),
        user_id=user.id,
        exp_timestamp=jwt_data.get("exp"),
    )
    return success_response("Logged out successfully.")


@auth_bp.post("/refresh")
@jwt_required(refresh=True)
def refresh():
    identity = get_jwt_identity()
    user = db.session.get(User, int(identity))
    if not user or not user.is_active or user.deleted_at is not None:
        return error_response("Account not found or inactive.", status_code=401)
    claims = {"role": user.role, "email": user.email}
    access_token = create_access_token(identity=str(user.id), additional_claims=claims)
    return success_response("Token refreshed.", data={"access_token": access_token})


@auth_bp.post("/forgot-password")
@rate_limit(max_requests=6, window_seconds=60, scope="auth_forgot_password")
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not validate_email(email):
        return error_response("Please enter a valid email address.", status_code=400)

    user = User.query.filter_by(email=email, deleted_at=None).first()
    resp_data = {}
    if user and user.is_active:
        otp_meta, err = auth_service.create_and_send_otp(user, email, "password_reset")
        if err:
            return error_response(err, status_code=429)
        if otp_meta and otp_meta.get("_test_otp"):
            resp_data["_test_otp"] = otp_meta["_test_otp"]

    # Always return generic message so email existence is never disclosed
    return success_response(
        "If an account exists for that email, a password reset OTP has been sent.",
        data=resp_data,
    )


@auth_bp.post("/reset-password")
@rate_limit(max_requests=10, window_seconds=60, scope="auth_reset_password")
def reset_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    otp_code = (data.get("otp") or "").strip()
    new_password = data.get("new_password") or ""

    if not validate_email(email) or not otp_code:
        return error_response("Email and verification code are required.", status_code=400)

    ok_pw, pw_msg = validate_password_strength(new_password)
    if not ok_pw:
        return error_response(pw_msg, errors={"new_password": pw_msg}, status_code=400)

    ok, err, _ = auth_service.verify_otp_code(email, "password_reset", otp_code)
    if not ok:
        return error_response(err, status_code=400)

    user = User.query.filter_by(email=email, deleted_at=None).first()
    if not user:
        return error_response("Password reset failed.", status_code=400)

    user.set_password(new_password)
    log_audit(user, "RESET_PASSWORD", "user", user.id, "Password reset via OTP")
    db.session.commit()
    return success_response("Password has been reset successfully. You may now log in.")


@auth_bp.get("/me")
@jwt_required_user
def me():
    user = get_current_user()
    return success_response("Current user retrieved.", data={"user": user.to_dict(include_profile=True)})
