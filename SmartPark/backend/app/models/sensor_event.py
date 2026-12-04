from datetime import datetime, timezone
from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class SensorEvent(db.Model):
    __tablename__ = "sensor_events"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    event_id = db.Column(db.String(80), nullable=False, unique=True, index=True)
    sensor_id = db.Column(
        db.Integer, db.ForeignKey("sensors.id", ondelete="CASCADE"), nullable=True, index=True
    )
    sensor_code = db.Column(db.String(60), nullable=False, index=True)
    slot_id = db.Column(
        db.Integer, db.ForeignKey("parking_slots.id", ondelete="SET NULL"), nullable=True, index=True
    )
    slot_code = db.Column(db.String(40), nullable=False)
    reported_status = db.Column(db.String(30), nullable=False)
    event_timestamp = db.Column(db.DateTime(timezone=True), nullable=False)
    processing_status = db.Column(
        db.Enum(
            "processed",
            "duplicate",
            "stale",
            "rejected",
            "unauthorized",
            name="event_processing_status_enum",
        ),
        nullable=False,
        default="processed",
        index=True,
    )
    rejection_reason = db.Column(db.String(255), nullable=True)
    raw_payload = db.Column(db.Text, nullable=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    sensor = db.relationship("Sensor", back_populates="events")

    def to_dict(self):
        return {
            "id": self.id,
            "event_id": self.event_id,
            "sensor_db_id": self.sensor_id,
            "sensor_id": self.sensor_code,
            "slot_id": self.slot_id,
            "slot_code": self.slot_code,
            "reported_status": self.reported_status,
            "event_timestamp": self.event_timestamp.isoformat() if self.event_timestamp else None,
            "processing_status": self.processing_status,
            "rejection_reason": self.rejection_reason,
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
