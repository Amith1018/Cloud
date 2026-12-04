"""
AWS Lambda Handler: Parking & Sensor Malfunction Event Notifications.

Invoked selectively by the Flask backend when critical sensor alerts or
maintenance transitions occur (not invoked for every routine sensor update).
"""

import json
import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _send_alert(recipient: str, subject: str, html_body: str) -> dict:
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    username = os.environ.get("SMTP_USERNAME", "")
    password = os.environ.get("SMTP_PASSWORD", "")
    sender = os.environ.get("MAIL_DEFAULT_SENDER") or username

    if not username or not password:
        return {"delivered": False, "reason": "smtp_credentials_missing"}

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = recipient
    msg.attach(MIMEText(html_body, "html"))

    for attempt in range(1, 3):
        try:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.starttls()
                server.login(username, password)
                server.sendmail(sender, [recipient], msg.as_string())
            return {"delivered": True, "attempt": attempt}
        except Exception as exc:
            if attempt == 2:
                return {"delivered": False, "reason": type(exc).__name__}
            time.sleep(0.5)
    return {"delivered": False, "reason": "failed"}


def lambda_handler(event, _context):
    payload = json.loads(event["body"]) if isinstance(event.get("body"), str) else event
    recipient = payload.get("recipient")
    subject = payload.get("subject", "SmartPark Sensor Alert")
    html_body = payload.get("html_body", "")

    if not recipient or not html_body:
        return {
            "statusCode": 400,
            "body": json.dumps({"success": False, "message": "Invalid event notification payload"}),
        }

    result = _send_alert(recipient, subject, html_body)
    return {
        "statusCode": 200 if result.get("delivered") else 502,
        "body": json.dumps({"success": result.get("delivered", False), "result": result}),
    }
