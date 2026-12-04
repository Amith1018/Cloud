from datetime import datetime, timezone
import os
from dotenv import load_dotenv
from flask import Flask
from sqlalchemy import text

from app.config import config_map
from app.extensions import db, migrate, jwt, cors
from app.models.user import TokenBlocklist
from app.routes import all_blueprints
from app.middleware.error_handler import register_error_handlers
from app.utils.responses import success_response, error_response


def create_app(config_name=None):
    from app.config import ENV_PATH, build_database_uri
    load_dotenv(ENV_PATH, override=False)
    env_name = config_name or os.getenv("FLASK_ENV", "development")
    cfg = config_map.get(env_name, config_map["development"])

    app = Flask(__name__)
    app.config.from_object(cfg)
    if env_name != "testing":
        app.config["SQLALCHEMY_DATABASE_URI"] = build_database_uri()
        app.config["AADHAAR_ENCRYPTION_KEY"] = os.getenv("AADHAAR_ENCRYPTION_KEY", "")
        smtp_user = os.getenv("SMTP_USERNAME") or os.getenv("MAIL_USERNAME", "")
        smtp_pass = os.getenv("SMTP_PASSWORD") or os.getenv("MAIL_PASSWORD", "")
        app.config["SMTP_HOST"] = os.getenv("SMTP_HOST", app.config["SMTP_HOST"])
        app.config["SMTP_PORT"] = int(os.getenv("SMTP_PORT", str(app.config["SMTP_PORT"])))
        app.config["SMTP_USERNAME"] = smtp_user
        app.config["SMTP_PASSWORD"] = smtp_pass
        app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER", "") or smtp_user

    if env_name == "production":
        from app.utils.validators import validate_fernet_key

        ok_key, key_err = validate_fernet_key(app.config.get("AADHAAR_ENCRYPTION_KEY", ""))
        if not ok_key:
            raise RuntimeError(f"Invalid production configuration: {key_err}")

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", ["http://localhost:5173"])}},
        supports_credentials=True,
    )

    @jwt.token_in_blocklist_loader
    def check_if_token_revoked(_jwt_header, jwt_payload):
        jti = jwt_payload.get("jti")
        return db.session.query(TokenBlocklist.id).filter_by(jti=jti).scalar() is not None

    @jwt.unauthorized_loader
    def missing_token_callback(reason):
        return error_response(f"Authentication required: {reason}", status_code=401)

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return error_response(f"Invalid authentication token: {reason}", status_code=401)

    @jwt.expired_token_loader
    def expired_token_callback(_jwt_header, _jwt_payload):
        return error_response("Authentication token has expired.", status_code=401)

    @jwt.revoked_token_loader
    def revoked_token_callback(_jwt_header, _jwt_payload):
        return error_response("Authentication token has been revoked.", status_code=401)

    # Register blueprints
    for bp in all_blueprints:
        app.register_blueprint(bp)

    # Health check for AWS ALB & monitoring
    @app.get("/api/health")
    def health_check():
        db_status = "connected"
        status_code = 200
        try:
            db.session.execute(text("SELECT 1"))
        except Exception:
            db_status = "disconnected"
            status_code = 503

        payload = {
            "service": "SmartPark API",
            "status": "healthy" if status_code == 200 else "degraded",
            "database": db_status,
            "region": app.config.get("AWS_REGION", "ap-southeast-1"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if status_code == 200:
            return success_response("Service healthy", data=payload, status_code=200)
        return error_response("Database connectivity issue", errors=payload, status_code=503)

    register_error_handlers(app)

    return app
