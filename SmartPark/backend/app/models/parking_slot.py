from datetime import datetime, timezone
from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class ParkingSlot(db.Model):
    __tablename__ = "parking_slots"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    parking_area_id = db.Column(
        db.Integer,
        db.ForeignKey("parking_areas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slot_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    floor_level = db.Column(db.String(30), nullable=False, default="Level 1")
    zone = db.Column(db.String(30), nullable=False, default="Zone A")
    slot_type = db.Column(
        db.Enum("standard", "ev", "disabled", "compact", name="slot_type_enum"),
        nullable=False,
        default="standard",
    )
    status = db.Column(
        db.Enum("available", "occupied", "reserved", "maintenance", name="slot_status_enum"),
        nullable=False,
        default="available",
        index=True,
    )
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    last_status_changed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    parking_area = db.relationship("ParkingArea", back_populates="slots")
    sensor = db.relationship("Sensor", back_populates="slot", uselist=False)
    reservations = db.relationship("Reservation", back_populates="slot", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "parking_area_id": self.parking_area_id,
            "parking_area_name": self.parking_area.name if self.parking_area else None,
            "slot_code": self.slot_code,
            "floor_level": self.floor_level,
            "zone": self.zone,
            "slot_type": self.slot_type,
            "status": self.status,
            "is_active": self.is_active,
            "is_demo": self.is_demo,
            "sensor_id": self.sensor.sensor_id if self.sensor and not self.sensor.deleted_at else None,
            "sensor_status": self.sensor.status if self.sensor and not self.sensor.deleted_at else None,
            "last_status_changed_at": (
                self.last_status_changed_at.isoformat() if self.last_status_changed_at else None
            ),
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
