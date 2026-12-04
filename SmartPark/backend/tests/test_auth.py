from datetime import datetime, timedelta, timezone
from app.extensions import db
from app.models.otp import OTPVerification
from app.models.user import User


def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["success"] is True
    assert body["data"]["database"] == "connected"


def test_registration_otp_verification_and_login(client, app):
    # Register new user
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alex Tan",
            "email": "alex@smartpark.test",
            "phone": "+65 9111 2222",
            "password": "Strong@Password1",
            "confirm_password": "Strong@Password1",
            "accepted_terms": True,
        },
    )
    assert reg.status_code == 201
    otp = reg.get_json()["data"]["_test_otp"]
    assert len(otp) == 6

    # Duplicate email prevented
    dup = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alex Duplicate",
            "email": "alex@smartpark.test",
            "password": "Strong@Password1",
            "confirm_password": "Strong@Password1",
            "accepted_terms": True,
        },
    )
    assert dup.status_code == 409

    # Login blocked before verification
    early_login = client.post(
        "/api/auth/login",
        json={"email": "alex@smartpark.test", "password": "Strong@Password1"},
    )
    assert early_login.status_code == 403

    # Invalid OTP rejected
    bad_otp = client.post(
        "/api/auth/verify-email",
        json={"email": "alex@smartpark.test", "otp": "000000"},
    )
    assert bad_otp.status_code == 400

    # Valid OTP succeeds
    ok_otp = client.post(
        "/api/auth/verify-email",
        json={"email": "alex@smartpark.test", "otp": otp},
    )
    assert ok_otp.status_code == 200
    assert "access_token" in ok_otp.get_json()["data"]

    # Reuse of already-used OTP fails
    reuse = client.post(
        "/api/auth/verify-email",
        json={"email": "alex@smartpark.test", "otp": otp},
    )
    assert reuse.status_code == 400

    # Login & logout revocation
    login = client.post(
        "/api/auth/login",
        json={"email": "alex@smartpark.test", "password": "Strong@Password1"},
    )
    assert login.status_code == 200
    token = login.get_json()["data"]["access_token"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200

    logout = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert logout.status_code == 200

    # Revoked token rejected
    me_after = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_after.status_code == 401


def test_expired_otp_and_password_reset(client, app):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Reset User",
            "email": "reset@smartpark.test",
            "password": "Strong@Password1",
            "confirm_password": "Strong@Password1",
            "accepted_terms": True,
        },
    )
    otp = reg.get_json()["data"]["_test_otp"]

    with app.app_context():
        rec = OTPVerification.query.filter_by(email="reset@smartpark.test").first()
        rec.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.session.commit()

    expired = client.post(
        "/api/auth/verify-email",
        json={"email": "reset@smartpark.test", "otp": otp},
    )
    assert expired.status_code == 400
    assert "expired" in expired.get_json()["message"].lower()

    # Verify user so password reset login can be tested
    with app.app_context():
        user = User.query.filter_by(email="reset@smartpark.test").first()
        user.is_verified = True
        db.session.commit()

    forgot = client.post("/api/auth/forgot-password", json={"email": "reset@smartpark.test"})
    assert forgot.status_code == 200
    reset_otp = forgot.get_json()["data"]["_test_otp"]

    reset = client.post(
        "/api/auth/reset-password",
        json={
            "email": "reset@smartpark.test",
            "otp": reset_otp,
            "new_password": "NewStrong@Password2",
        },
    )
    assert reset.status_code == 200

    new_login = client.post(
        "/api/auth/login",
        json={"email": "reset@smartpark.test", "password": "NewStrong@Password2"},
    )
    assert new_login.status_code == 200


def test_unauthorized_access(client):
    resp = client.get("/api/dashboard/admin")
    assert resp.status_code == 401


def test_welcome_email_template_format():
    from app.services.email_service import render_email_template

    subject, html = render_email_template("welcome", {"full_name": "Priya"})
    assert "Welcome to SmartPark!" in subject
    assert "Hello Priya! 👋" in html
    assert "Park Smart. Save Time. Drive Happy! 💙" in html
    assert "Team SmartPark" in html


def test_direct_smtp_delivery_and_failure_retry(client, app, monkeypatch):
    import smtplib

    app.config["SMTP_SKIP_IN_TESTS"] = False
    app.config["SMTP_USERNAME"] = "sender@gmail.com"
    app.config["SMTP_PASSWORD"] = "abcd efgh ijkl mnop"
    app.config["MAIL_DEFAULT_SENDER"] = "sender@gmail.com"

    try:
        # 1. Simulate SMTP auth failure on registration -> returns 502 and leaves no active OTP/user
        class FailSMTP:
            def __init__(self, host, port, timeout=10):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self):
                pass

            def login(self, user, pw):
                raise smtplib.SMTPAuthenticationError(535, b"Bad credentials")

        monkeypatch.setattr(smtplib, "SMTP", FailSMTP)
        fail_reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "SMTP Test",
                "email": "smtp@smartpark.test",
                "password": "Strong@Password1",
                "confirm_password": "Strong@Password1",
                "accepted_terms": True,
            },
        )
        assert fail_reg.status_code == 502
        with app.app_context():
            assert OTPVerification.query.filter_by(email="smtp@smartpark.test").count() == 0
            assert User.query.filter_by(email="smtp@smartpark.test").count() == 0

        # 2. Simulate working Gmail SMTP -> registration succeeds immediately without cooldown lock
        sent_messages = []

        class OkSMTP:
            def __init__(self, host, port, timeout=10):
                self.host = host
                self.port = port

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def starttls(self):
                pass

            def login(self, user, pw):
                assert pw == "abcdefghijklmnop"

            def sendmail(self, sender, recipients, msg):
                sent_messages.append((sender, recipients, msg))

        monkeypatch.setattr(smtplib, "SMTP", OkSMTP)
        ok_reg = client.post(
            "/api/auth/register",
            json={
                "full_name": "SMTP Test",
                "email": "smtp@smartpark.test",
                "password": "Strong@Password1",
                "confirm_password": "Strong@Password1",
                "accepted_terms": True,
            },
        )
        assert ok_reg.status_code == 201
        assert len(sent_messages) == 1
    finally:
        app.config["SMTP_SKIP_IN_TESTS"] = True
        app.config["SMTP_USERNAME"] = ""
        app.config["SMTP_PASSWORD"] = ""
