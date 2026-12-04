import json
import smtplib
import socket
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import boto3
from botocore.exceptions import BotoCoreError, ClientError
from flask import current_app


def _wrap_brand_template(title: str, preheader: str, body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
</head>
<body style="margin:0;padding:0;background-color:#f3f5f9;font-family:'Inter',Arial,sans-serif;color:#0f172a;">
  <span style="display:none;color:transparent;visibility:hidden;opacity:0;height:0;width:0;">{preheader}</span>
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:32px 16px;background-color:#f3f5f9;">
    <tr>
      <td align="center">
        <table role="presentation" width="600" cellspacing="0" cellpadding="0" style="max-width:600px;width:100%;background:#ffffff;border-radius:12px;overflow:hidden;border:1px solid #e2e8f0;box-shadow:0 4px 16px rgba(15,23,42,0.06);">
          <tr>
            <td style="background:linear-gradient(135deg,#0f294a 0%,#1d4ed8 100%);padding:24px 32px;">
              <h1 style="margin:0;color:#ffffff;font-size:22px;font-weight:700;letter-spacing:-0.02em;">SmartPark</h1>
              <p style="margin:4px 0 0;color:#bfdbfe;font-size:13px;">Find Your Space. Save Your Time.</p>
            </td>
          </tr>
          <tr>
            <td style="padding:32px;">
              {body_html}
            </td>
          </tr>
          <tr>
            <td style="padding:20px 32px;background-color:#f8fafc;border-top:1px solid #e2e8f0;font-size:12px;color:#64748b;">
              <p style="margin:0;">SmartPark Urban Mobility Platform &bull; Automated Notification</p>
              <p style="margin:6px 0 0;">Please do not reply directly to this automated email.</p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def render_email_template(template_name: str, context: dict) -> tuple[str, str]:
    name = context.get("full_name", "Driver")

    if template_name == "registration_otp":
        otp = context.get("otp", "")
        minutes = context.get("expiry_minutes", 5)
        subject = "SmartPark - Verify Your Email Address"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">Verify Your Email</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.6;">Hello {name}, welcome to SmartPark. Use the one-time verification code below to activate your account:</p>
          <div style="margin:24px 0;padding:18px;background:#eff6ff;border:1px dashed #2563eb;border-radius:8px;text-align:center;">
            <span style="font-size:32px;font-weight:700;letter-spacing:8px;color:#1d4ed8;">{otp}</span>
          </div>
          <p style="margin:0;font-size:13px;color:#475569;">This code expires in <strong>{minutes} minutes</strong>. Never share your OTP with anyone.</p>
        """
        return subject, _wrap_brand_template(subject, f"Your SmartPark OTP is {otp}", body)

    if template_name == "login_otp":
        otp = context.get("otp", "")
        minutes = context.get("expiry_minutes", 5)
        subject = "SmartPark - Login Verification Code"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">Login Verification</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.6;">Hello {name}, enter this code to complete your SmartPark sign-in:</p>
          <div style="margin:24px 0;padding:18px;background:#eff6ff;border:1px dashed #2563eb;border-radius:8px;text-align:center;">
            <span style="font-size:32px;font-weight:700;letter-spacing:8px;color:#1d4ed8;">{otp}</span>
          </div>
          <p style="margin:0;font-size:13px;color:#475569;">Valid for {minutes} minutes. If this wasn't you, reset your password immediately.</p>
        """
        return subject, _wrap_brand_template(subject, f"Your login code is {otp}", body)

    if template_name == "password_reset":
        otp = context.get("otp", "")
        minutes = context.get("expiry_minutes", 5)
        subject = "SmartPark - Password Reset Verification"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">Password Reset Request</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.6;">Hello {name}, we received a request to reset your SmartPark password. Use this verification code:</p>
          <div style="margin:24px 0;padding:18px;background:#eff6ff;border:1px dashed #2563eb;border-radius:8px;text-align:center;">
            <span style="font-size:32px;font-weight:700;letter-spacing:8px;color:#1d4ed8;">{otp}</span>
          </div>
          <p style="margin:0;font-size:13px;color:#475569;">This code expires in {minutes} minutes. If you did not request a reset, you can safely ignore this message.</p>
        """
        return subject, _wrap_brand_template(subject, "Password reset verification code", body)

    if template_name == "welcome":
        subject = "Welcome to SmartPark! 🚗"
        body = f"""
          <p style="margin:0 0 14px;font-size:16px;font-weight:600;color:#0f294a;">Hello {name}! 👋</p>
          <h2 style="margin:0 0 12px;font-size:20px;color:#1d4ed8;">Welcome to SmartPark! 🚗</h2>
          <p style="margin:0 0 12px;font-size:15px;line-height:1.6;">We're happy to have you with us!</p>
          <p style="margin:0 0 18px;font-size:15px;line-height:1.6;">Your smarter parking experience starts here. Find available parking spaces, reserve your preferred slots, and enjoy a hassle-free parking experience.</p>
          <div style="margin:20px 0;padding:18px 20px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:10px;">
            <p style="margin:0 0 10px;font-size:15px;font-weight:700;color:#0f294a;">✨ What's waiting for you?</p>
            <ul style="margin:0;padding-left:18px;font-size:14px;line-height:1.8;color:#334155;">
              <li>🅿️ Real-time parking availability</li>
              <li>📍 Easy parking slot discovery</li>
              <li>🎫 Quick and convenient reservations</li>
              <li>🔔 Booking confirmations and notifications</li>
            </ul>
          </div>
          <p style="margin:18px 0 12px;font-size:15px;font-weight:700;color:#1d4ed8;">Park Smart. Save Time. Drive Happy! 💙</p>
          <p style="margin:0 0 16px;font-size:14px;color:#334155;">Thank you for choosing SmartPark.</p>
          <p style="margin:0;font-size:14px;line-height:1.6;color:#475569;">
            Best regards,<br/>
            <strong>Team SmartPark</strong><br/>
            <em>Smart Parking Occupancy &amp; Guidance System</em>
          </p>
        """
        return subject, _wrap_brand_template(subject, "Welcome to SmartPark!", body)

    if template_name == "reservation_confirmation":
        code = context.get("reservation_code", "")
        area = context.get("parking_area_name", "")
        slot = context.get("slot_code", "")
        start = context.get("start_time", "")
        end = context.get("end_time", "")
        amount = context.get("estimated_amount", "0.00")
        currency = context.get("currency", "SGD")
        subject = f"SmartPark - Reservation Confirmed ({code})"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">Reservation Confirmed</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.6;">Hello {name}, your parking space has been reserved.</p>
          <table role="presentation" width="100%" cellspacing="0" cellpadding="8" style="background:#f8fafc;border-radius:8px;border:1px solid #e2e8f0;font-size:14px;">
            <tr><td style="color:#64748b;">Booking Code</td><td style="font-weight:600;text-align:right;">{code}</td></tr>
            <tr><td style="color:#64748b;">Parking Location</td><td style="font-weight:600;text-align:right;">{area}</td></tr>
            <tr><td style="color:#64748b;">Assigned Slot</td><td style="font-weight:600;text-align:right;">{slot}</td></tr>
            <tr><td style="color:#64748b;">Start Time (UTC)</td><td style="font-weight:600;text-align:right;">{start}</td></tr>
            <tr><td style="color:#64748b;">End Time (UTC)</td><td style="font-weight:600;text-align:right;">{end}</td></tr>
            <tr><td style="color:#64748b;">Estimated Fee</td><td style="font-weight:600;text-align:right;color:#15803d;">{currency} {amount}</td></tr>
          </table>
          <p style="margin:16px 0 0;font-size:13px;color:#475569;">Note: Payment is handled outside this reservation portal at the facility exit/kiosk.</p>
        """
        return subject, _wrap_brand_template(subject, f"Reservation {code} confirmed", body)

    if template_name == "reservation_cancellation":
        code = context.get("reservation_code", "")
        area = context.get("parking_area_name", "")
        slot = context.get("slot_code", "")
        reason = context.get("reason", "Cancelled by user")
        subject = f"SmartPark - Reservation Cancelled ({code})"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">Reservation Cancelled</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.6;">Hello {name}, your reservation <strong>{code}</strong> at <strong>{area}</strong> (Slot {slot}) has been cancelled.</p>
          <p style="margin:0;font-size:14px;color:#475569;">Reason: {reason}</p>
        """
        return subject, _wrap_brand_template(subject, f"Reservation {code} cancelled", body)

    if template_name == "parking_reminder":
        code = context.get("reservation_code", "")
        area = context.get("parking_area_name", "")
        slot = context.get("slot_code", "")
        start = context.get("start_time", "")
        subject = f"SmartPark - Upcoming Parking Reminder ({code})"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">Upcoming Reservation Reminder</h2>
          <p style="margin:0 0 16px;font-size:15px;line-height:1.6;">Hello {name}, your booking <strong>{code}</strong> at <strong>{area}</strong> (Slot {slot}) begins at <strong>{start}</strong>.</p>
        """
        return subject, _wrap_brand_template(subject, "Upcoming parking reminder", body)

    if template_name == "sensor_alert":
        sensor_id = context.get("sensor_id", "")
        area = context.get("parking_area_name", "Unknown Area")
        status = context.get("status", "offline")
        detail = context.get("detail", "Sensor reported an error or missed heartbeat.")
        subject = f"SmartPark Alert - Sensor {sensor_id} ({status.upper()})"
        body = f"""
          <h2 style="margin:0 0 12px;font-size:20px;color:#b91c1c;">Sensor Malfunction / Offline Alert</h2>
          <p style="margin:0 0 12px;font-size:15px;">Sensor <strong>{sensor_id}</strong> at <strong>{area}</strong> requires attention.</p>
          <p style="margin:0;font-size:14px;color:#475569;">Status: <strong>{status}</strong><br/>Detail: {detail}</p>
        """
        return subject, _wrap_brand_template(subject, f"Sensor alert for {sensor_id}", body)

    # admin_alert or generic
    title = context.get("title", "SmartPark System Alert")
    message = context.get("message", "")
    subject = f"SmartPark - {title}"
    body = f"""
      <h2 style="margin:0 0 12px;font-size:20px;color:#0f294a;">{title}</h2>
      <p style="margin:0;font-size:15px;line-height:1.6;">{message}</p>
    """
    return subject, _wrap_brand_template(subject, title, body)


def _send_via_smtp(recipient: str, subject: str, html_body: str) -> tuple[bool, str]:
    host = current_app.config.get("SMTP_HOST", "smtp.gmail.com")
    port = int(current_app.config.get("SMTP_PORT", 587))
    username = current_app.config.get("SMTP_USERNAME", "")
    password = current_app.config.get("SMTP_PASSWORD", "")
    if host == "smtp.gmail.com" and password:
        password = password.replace(" ", "")
    sender = current_app.config.get("MAIL_DEFAULT_SENDER") or username
    use_tls = current_app.config.get("MAIL_USE_TLS", True)
    timeout = int(current_app.config.get("SMTP_TIMEOUT", 10))
    max_retries = int(current_app.config.get("SMTP_MAX_RETRIES", 2))

    if not username or not password:
        current_app.logger.info(
            "SMTP not configured (missing SMTP_USERNAME/SMTP_PASSWORD); email to %s skipped.",
            recipient,
        )
        return False, "smtp_not_configured"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html"))

    last_err = "unknown_error"
    for attempt in range(1, max_retries + 2):
        try:
            with smtplib.SMTP(host, port, timeout=timeout) as server:
                if use_tls:
                    server.starttls()
                server.login(username, password)
                server.sendmail(sender, [recipient], msg.as_string())
            return True, "sent"
        except smtplib.SMTPAuthenticationError:
            current_app.logger.error("SMTP authentication failed while sending to %s.", recipient)
            return False, "smtp_auth_failed"
        except (smtplib.SMTPException, socket.timeout, OSError) as exc:
            last_err = type(exc).__name__
            current_app.logger.warning(
                "SMTP attempt %d failed for %s (%s).", attempt, recipient, last_err
            )
            if attempt <= max_retries:
                time.sleep(0.4 * attempt)
    return False, f"smtp_error:{last_err}"


def _invoke_lambda(function_name: str, payload: dict) -> tuple[bool, str]:
    region = current_app.config.get("AWS_REGION", "ap-southeast-1")
    try:
        client = boto3.client("lambda", region_name=region)
        client.invoke(
            FunctionName=function_name,
            InvocationType="Event",
            Payload=json.dumps(payload).encode("utf-8"),
        )
        return True, "lambda_dispatched"
    except (BotoCoreError, ClientError, Exception) as exc:
        current_app.logger.warning(
            "Lambda invocation failed (%s): %s", function_name, type(exc).__name__
        )
        return False, f"lambda_error:{type(exc).__name__}"


def send_templated_email(
    recipient: str,
    template_name: str,
    context: dict,
    lambda_category: str = "email",
) -> dict:
    subject, html_body = render_email_template(template_name, context)

    if current_app.config.get("USE_LAMBDA_NOTIFICATIONS", False):
        fn_map = {
            "otp": current_app.config.get("LAMBDA_OTP_FUNCTION", "smartpark-otp-notifier"),
            "email": current_app.config.get("LAMBDA_EMAIL_FUNCTION", "smartpark-email-notifier"),
            "event": current_app.config.get("LAMBDA_EVENT_FUNCTION", "smartpark-event-notifier"),
        }
        fn_name = fn_map.get(lambda_category, fn_map["email"])
        dispatched, status = _invoke_lambda(
            fn_name,
            {
                "recipient": recipient,
                "subject": subject,
                "html_body": html_body,
                "template_name": template_name,
            },
        )
        if dispatched:
            return {"delivered": True, "status": status, "subject": subject}

    delivered, status = _send_via_smtp(recipient, subject, html_body)
    return {"delivered": delivered, "status": status, "subject": subject}
