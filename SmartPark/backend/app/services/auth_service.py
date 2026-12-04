import secrets
from datetime import datetime, timedelta, timezone
from flask import current_app
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, create_refresh_token
from app.extensions import db
from app.models.user import User, UserProfile, TokenBlocklist
from app.models.otp import OTPVerification
from app.models.notification import Notification
from app.services.email_service import send_templated_email
from app.utils.validators import ensure_utc


def utc_now():
    return datetime.now(timezone.utc)


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1000000):06d}"


def create_and_send_otp(user: User, email: str, purpose: str):
    now = utc_now()
    cooldown = int(current_app.config.get("OTP_RESEND_COOLDOWN_SECONDS", 60))
    expiry_minutes = int(current_app.config.get("OTP_EXPIRY_MINUTES", 5))
    max_attempts = int(current_app.config.get("OTP_MAX_ATTEMPTS", 5))

    recent = (
        OTPVerification.query.filter_by(email=email.lower(), purpose=purpose, is_used=False)
        .order_by(OTPVerification.created_at.desc())
        .first()
    )
    if recent and recent.last_sent_at:
        elapsed = (now - ensure_utc(recent.last_sent_at)).total_seconds()
        if elapsed < cooldown:
            wait_sec = max(1, int(cooldown - elapsed))
            return None, f"Please wait {wait_sec} seconds before requesting another OTP.", 429

    raw_otp = generate_otp_code()
    template_map = {
        "registration": "registration_otp",
        "password_reset": "password_reset",
        "login_verification": "login_otp",
    }
    email_result = send_templated_email(
        recipient=email.lower(),
        template_name=template_map.get(purpose, "registration_otp"),
        context={
            "full_name": user.full_name if user else "SmartPark User",
            "otp": raw_otp,
            "expiry_minutes": expiry_minutes,
        },
    )
    if not email_result.get("delivered"):
        # Avoid creating or invalidating active OTP records when SMTP delivery fails
        return (
            None,
            "Unable to deliver verification email via SMTP. Please try again shortly.",
            502,
        )

    # Invalidate any older active OTPs only after the new email is delivered
    OTPVerification.query.filter_by(email=email.lower(), purpose=purpose, is_used=False).update(
        {"is_used": True}
    )

    record = OTPVerification(
        user_id=user.id if user else None,
        email=email.lower(),
        purpose=purpose,
        otp_hash=generate_password_hash(raw_otp, method="pbkdf2:sha256"),
        attempts=0,
        max_attempts=max_attempts,
        is_used=False,
        expires_at=now + timedelta(minutes=expiry_minutes),
        last_sent_at=now,
    )
    db.session.add(record)
    db.session.commit()

    return {
        "email_result": email_result,
        "expires_in_minutes": expiry_minutes,
        # Exposed only in testing mode so automated tests without SMTP can verify OTP flows
        "_test_otp": raw_otp if current_app.config.get("TESTING") else None,
    }, None, 200


def verify_otp_code(email: str, purpose: str, otp_code: str):
    now = utc_now()
    record = (
        OTPVerification.query.filter_by(email=email.lower(), purpose=purpose, is_used=False)
        .order_by(OTPVerification.created_at.desc())
        .first()
    )
    if not record:
        return False, "Invalid or expired verification code.", None

    if ensure_utc(record.expires_at) < now:
        record.is_used = True
        db.session.commit()
        return False, "Verification code has expired. Please request a new one.", None

    if record.attempts >= record.max_attempts:
        record.is_used = True
        db.session.commit()
        return False, "Maximum verification attempts exceeded. Please request a new code.", None

    record.attempts += 1
    if not check_password_hash(record.otp_hash, str(otp_code).strip()):
        if record.attempts >= record.max_attempts:
            record.is_used = True
        db.session.commit()
        remaining = max(0, record.max_attempts - record.attempts)
        return (
            False,
            f"Invalid verification code. {remaining} attempt(s) remaining."
            if remaining > 0
            else "Maximum verification attempts exceeded. Please request a new code.",
            None,
        )

    record.is_used = True
    db.session.commit()
    return True, None, record


def register_user(full_name: str, email: str, phone: str, password: str):
    normalized_email = email.strip().lower()
    existing = User.query.filter_by(email=normalized_email).first()
    if existing:
        return None, "An account with this email already exists.", 409

    user = User(
        full_name=full_name.strip(),
        email=normalized_email,
        phone=phone.strip() if phone else None,
        role="driver",
        is_verified=False,
        is_active=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    profile = UserProfile(user_id=user.id)
    db.session.add(profile)

    welcome_notif = Notification(
        user_id=user.id,
        title="Verify Your Email",
        message="Please enter the 6-digit OTP sent to your email to verify your SmartPark account.",
        category="security",
        channel="in_app",
        delivery_status="sent",
    )
    db.session.add(welcome_notif)
    db.session.flush()

    otp_meta, otp_err, otp_status = create_and_send_otp(user, normalized_email, "registration")
    if otp_err:
        db.session.rollback()
        return None, otp_err, otp_status

    return {"user": user, "otp_meta": otp_meta}, None, 201


def issue_tokens_for_user(user: User):
    claims = {"role": user.role, "email": user.email}
    access_token = create_access_token(identity=str(user.id), additional_claims=claims)
    refresh_token = create_refresh_token(identity=str(user.id), additional_claims=claims)
    return {"access_token": access_token, "refresh_token": refresh_token}


def revoke_token(jti: str, token_type: str, user_id: int, exp_timestamp: int | None = None):
    if not jti:
        return
    if TokenBlocklist.query.filter_by(jti=jti).first():
        return
    expires_at = (
        datetime.fromtimestamp(exp_timestamp, tz=timezone.utc) if exp_timestamp else None
    )
    entry = TokenBlocklist(
        jti=jti,
        token_type=token_type,
        user_id=user_id,
        expires_at=expires_at,
    )
    db.session.add(entry)
    db.session.commit()
