import os
from pathlib import Path
from datetime import timedelta
from urllib.parse import quote_plus
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(ENV_PATH)


def _parse_bool(val, default=False):
    if val is None:
        return default
    return str(val).strip().lower() in ("1", "true", "yes", "on")


def build_database_uri():
    explicit = os.getenv("DATABASE_URL")
    if explicit:
        return explicit
    db_user = os.getenv("DB_USER", "root")
    db_pass = quote_plus(os.getenv("DB_PASSWORD", ""))
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "smartpark")
    return f"mysql+pymysql://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-smartpark-secret-change-in-production")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-smartpark-jwt-secret-change-in-production")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_ACCESS_MINUTES", "30")))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.getenv("JWT_REFRESH_DAYS", "7")))
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_BLACKLIST_ENABLED = True

    SQLALCHEMY_DATABASE_URI = build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # CORS
    FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", FRONTEND_URL).split(",")
        if origin.strip()
    ]

    # SMTP Email
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME = os.getenv("SMTP_USERNAME") or os.getenv("MAIL_USERNAME", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD") or os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "") or SMTP_USERNAME
    MAIL_USE_TLS = _parse_bool(os.getenv("MAIL_USE_TLS", "true"), True)
    SMTP_TIMEOUT = int(os.getenv("SMTP_TIMEOUT", "10"))
    SMTP_MAX_RETRIES = int(os.getenv("SMTP_MAX_RETRIES", "2"))

    # OTP Policy
    OTP_EXPIRY_MINUTES = int(os.getenv("OTP_EXPIRY_MINUTES", "5"))
    OTP_RESEND_COOLDOWN_SECONDS = int(os.getenv("OTP_RESEND_COOLDOWN_SECONDS", "60"))
    OTP_MAX_ATTEMPTS = int(os.getenv("OTP_MAX_ATTEMPTS", "5"))

    # Sensor & Polling
    SENSOR_API_SECRET = os.getenv("SENSOR_API_SECRET", "dev-sensor-secret-change-in-production")
    SENSOR_STALE_SECONDS = int(os.getenv("SENSOR_STALE_SECONDS", "300"))
    SENSOR_OFFLINE_THRESHOLD_SECONDS = int(os.getenv("SENSOR_OFFLINE_THRESHOLD_SECONDS", "120"))
    PARKING_POLL_INTERVAL = int(os.getenv("PARKING_POLL_INTERVAL", "5000"))

    # Reservations
    RESERVATION_EXPIRY_MINUTES = int(os.getenv("RESERVATION_EXPIRY_MINUTES", "15"))

    # AWS / Lambda
    AWS_REGION = os.getenv("AWS_REGION", "ap-southeast-1")
    USE_LAMBDA_NOTIFICATIONS = _parse_bool(os.getenv("USE_LAMBDA_NOTIFICATIONS", "false"), False)
    LAMBDA_OTP_FUNCTION = os.getenv("LAMBDA_OTP_FUNCTION", "smartpark-otp-notifier")
    LAMBDA_EMAIL_FUNCTION = os.getenv("LAMBDA_EMAIL_FUNCTION", "smartpark-email-notifier")
    LAMBDA_EVENT_FUNCTION = os.getenv("LAMBDA_EVENT_FUNCTION", "smartpark-event-notifier")


class DevelopmentConfig(BaseConfig):
    DEBUG = True


class StagingConfig(BaseConfig):
    DEBUG = False


class ProductionConfig(BaseConfig):
    DEBUG = False


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv("TEST_DATABASE_URL", "sqlite:///:memory:")
    SQLALCHEMY_ENGINE_OPTIONS = {}
    SMTP_USERNAME = ""
    SMTP_PASSWORD = ""
    MAIL_DEFAULT_SENDER = ""
    OTP_RESEND_COOLDOWN_SECONDS = 2
    OTP_MAX_ATTEMPTS = 3


config_map = {
    "development": DevelopmentConfig,
    "staging": StagingConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
