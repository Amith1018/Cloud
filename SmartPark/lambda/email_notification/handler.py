"""
AWS Lambda Handler: Reservation & General Email Notification Dispatch.
"""

import json
import os
import smtplib
import time
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def _dispatch(recipient: str, subject: str, html_body: str) -> dict:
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

    for attempt in range(1, 4):
        try:
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.starttls()
                server.login(username, password)
                server.sendmail(sender, [recipient], msg.as_string())
            return {"delivered": True, "attempt": attempt}
        except smtplib.SMTPAuthenticationError:
            return {"delivered": False, "reason": "smtp_auth_failed"}
        except Exception as exc:
            if attempt == 3:
                return {"delivered": False, "reason": type(exc).__name__}
            time.sleep(0.5 * attempt)
    return {"delivered": False, "reason": "max_retries_exceeded"}


def lambda_handler(event, _context):
    payload = json.loads(event["body"]) if isinstance(event.get("body"), str) else event
    recipient = payload.get("recipient")
    subject = payload.get("subject", "SmartPark Reservation Update")
    html_body = payload.get("html_body", "")

    if not recipient or not html_body:
        return {
            "statusCode": 400,
            "body": json.dumps({"success": False, "message": "recipient and html_body are required"}),
        }

    result = _dispatch(recipient, subject, html_body)
    return {
        "statusCode": 200 if result.get("delivered") else 502,
        "body": json.dumps({"success": result.get("delivered", False), "result": result}),
    }
