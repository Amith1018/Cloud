import base64
import hashlib
import re
from datetime import datetime, timezone
from cryptography.fernet import Fernet

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")
AADHAAR_REGEX = re.compile(r"^\d{12}$")


def validate_aadhaar_number(aadhaar: str):
    if not aadhaar or not isinstance(aadhaar, str):
        return False, "Aadhaar Number is required and must be exactly 12 digits."
    cleaned = aadhaar.strip()
    if not AADHAAR_REGEX.match(cleaned):
        return False, "Aadhaar Number must contain exactly 12 digits (digits only)."
    return True, None


def mask_aadhaar_number(aadhaar: str) -> str:
    cleaned = str(aadhaar or "").strip()
    if len(cleaned) < 4:
        return "XXXX-XXXX-XXXX"
    return f"XXXX-XXXX-{cleaned[-4:]}"


def _derive_fernet_key(secret: str) -> bytes:
    raw = (secret or "smartpark-fallback-encryption-key").strip()
    try:
        Fernet(raw.encode("utf-8"))
        return raw.encode("utf-8")
    except Exception:
        digest = hashlib.sha256(raw.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)


def encrypt_aadhaar_number(aadhaar: str, secret: str) -> str:
    fernet = Fernet(_derive_fernet_key(secret))
    return fernet.encrypt(str(aadhaar).strip().encode("utf-8")).decode("utf-8")


def validate_email(email: str) -> bool:
    if not email or not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))


def validate_phone(phone: str) -> bool:
    if not phone:
        return True
    return bool(PHONE_REGEX.match(str(phone).strip()))


def validate_password_strength(password: str):
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one digit."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?]", password):
        return False, "Password must contain at least one special character."
    return True, None


def sanitize_text(value: str, max_len: int = 255) -> str:
    if value is None:
        return ""
    cleaned = re.sub(r"[<>]", "", str(value)).strip()
    return cleaned[:max_len]


def parse_iso_utc(dt_str: str):
    if not dt_str or not isinstance(dt_str, str):
        return None
    normalized = dt_str.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def ensure_utc(dt: datetime):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
