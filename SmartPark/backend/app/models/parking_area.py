from datetime import datetime, timezone
from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


operator_parking_areas = db.Table(
    "operator_parking_areas",
    db.Column(
        "operator_id",
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "parking_area_id",
        db.Integer,
        db.ForeignKey("parking_areas.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column("assigned_at", db.DateTime(timezone=True), nullable=False, default=utc_now),
)


class ParkingArea(db.Model):
    __tablename__ = "parking_areas"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    name = db.Column(db.String(150), nullable=False)
    address = db.Column(db.String(255), nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    parking_type = db.Column(
        db.Enum(
            "multi_story",
            "surface",
            "underground",
            "ev_hub",
            "street",
            name="parking_type_enum",
        ),
        nullable=False,
        default="multi_story",
    )
    latitude = db.Column(db.Numeric(10, 7), nullable=True)
    longitude = db.Column(db.Numeric(10, 7), nullable=True)
    total_slots = db.Column(db.Integer, nullable=False, default=0)
    hourly_rate = db.Column(db.Numeric(10, 2), nullable=False, default=2.50)
    currency = db.Column(db.String(10), nullable=False, default="SGD")
    operating_hours = db.Column(db.String(100), nullable=False, default="00:00 - 23:59 (24/7)")
    contact_phone = db.Column(db.String(30), nullable=True)
    contact_email = db.Column(db.String(255), nullable=True)
    rules = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    slots = db.relationship(
        "ParkingSlot",
        back_populates="parking_area",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    sensors = db.relationship("Sensor", back_populates="parking_area", lazy="dynamic")
    reservations = db.relationship("Reservation", back_populates="parking_area", lazy="dynamic")
    operators = db.relationship(
        "User",
        secondary=operator_parking_areas,
        back_populates="assigned_areas",
    )

    def compute_slot_summary(self):
        active_slots = [s for s in self.slots.all() if not s.deleted_at]
        total = len(active_slots)
        available = sum(1 for s in active_slots if s.status == "available")
        occupied = sum(1 for s in active_slots if s.status == "occupied")
        reserved = sum(1 for s in active_slots if s.status == "reserved")
        maintenance = sum(1 for s in active_slots if s.status == "maintenance")
        availability_pct = round((available / total) * 100, 1) if total > 0 else 0.0
        return {
            "total_slots": total,
            "available_slots": available,
            "occupied_slots": occupied,
            "reserved_slots": reserved,
            "maintenance_slots": maintenance,
            "availability_percentage": availability_pct,
        }

    def to_dict(self, include_slots=False):
        summary = self.compute_slot_summary()
        data = {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "address": self.address,
            "city": self.city,
            "parking_type": self.parking_type,
            "latitude": float(self.latitude) if self.latitude is not None else None,
            "longitude": float(self.longitude) if self.longitude is not None else None,
            "hourly_rate": float(self.hourly_rate),
            "currency": self.currency,
            "operating_hours": self.operating_hours,
            "contact_phone": self.contact_phone,
            "contact_email": self.contact_email,
            "rules": self.rules,
            "is_active": self.is_active,
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            **summary,
        }
        if include_slots:
            active_slots = [
                s.to_dict() for s in sorted(
                    [sl for sl in self.slots.all() if not sl.deleted_at],
                    key=lambda x: (x.floor_level or "", x.slot_code),
                )
            ]
            data["slots"] = active_slots
        return data
