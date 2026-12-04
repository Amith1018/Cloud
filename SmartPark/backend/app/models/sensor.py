from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class Sensor(db.Model):
    __tablename__ = "sensors"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    sensor_id = db.Column(db.String(60), nullable=False, unique=True, index=True)
    api_key_hash = db.Column(db.String(255), nullable=False)
    parking_area_id = db.Column(
        db.Integer, db.ForeignKey("parking_areas.id", ondelete="SET NULL"), nullable=True, index=True
    )
    slot_id = db.Column(
        db.Integer, db.ForeignKey("parking_slots.id", ondelete="SET NULL"), nullable=True, unique=True
    )
    hardware_model = db.Column(db.String(100), nullable=False, default="SmartPark-Ultrasonic-v2")
    firmware_version = db.Column(db.String(40), nullable=False, default="2.1.0")
    status = db.Column(
        db.Enum("online", "offline", "error", "maintenance", name="sensor_status_enum"),
        nullable=False,
        default="online",
        index=True,
    )
    last_heartbeat_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_event_at = db.Column(db.DateTime(timezone=True), nullable=True)
    error_count = db.Column(db.Integer, nullable=False, default=0)
    duplicate_count = db.Column(db.Integer, nullable=False, default=0)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    registered_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    parking_area = db.relationship("ParkingArea", back_populates="sensors")
    slot = db.relationship("ParkingSlot", back_populates="sensor")
    events = db.relationship(
        "SensorEvent",
        back_populates="sensor",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def set_api_key(self, raw_key: str):
        self.api_key_hash = generate_password_hash(raw_key, method="pbkdf2:sha256")

    def verify_api_key(self, raw_key: str) -> bool:
        if not raw_key or not self.api_key_hash:
            return False
        return check_password_hash(self.api_key_hash, raw_key)

    def to_dict(self):
        return {
            "id": self.id,
            "sensor_id": self.sensor_id,
            "parking_area_id": self.parking_area_id,
            "parking_area_name": self.parking_area.name if self.parking_area else None,
            "slot_id": self.slot_id,
            "slot_code": self.slot.slot_code if self.slot else None,
            "slot_status": self.slot.status if self.slot else None,
            "hardware_model": self.hardware_model,
            "firmware_version": self.firmware_version,
            "status": self.status,
            "last_heartbeat_at": self.last_heartbeat_at.isoformat() if self.last_heartbeat_at else None,
            "last_event_at": self.last_event_at.isoformat() if self.last_event_at else None,
            "error_count": self.error_count,
            "duplicate_count": self.duplicate_count,
            "is_demo": self.is_demo,
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
