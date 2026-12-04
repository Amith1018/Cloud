from datetime import datetime, timezone
from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class Reservation(db.Model):
    __tablename__ = "reservations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reservation_code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    user_id = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parking_area_id = db.Column(
        db.Integer,
        db.ForeignKey("parking_areas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    slot_id = db.Column(
        db.Integer,
        db.ForeignKey("parking_slots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    vehicle_number = db.Column(db.String(40), nullable=False)
    aadhaar_encrypted = db.Column(db.Text, nullable=True)
    aadhaar_masked = db.Column(db.String(20), nullable=True)
    start_time = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    end_time = db.Column(db.DateTime(timezone=True), nullable=False, index=True)
    duration_hours = db.Column(db.Numeric(6, 2), nullable=False)
    hourly_rate = db.Column(db.Numeric(10, 2), nullable=False)
    estimated_amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(10), nullable=False, default="SGD")
    status = db.Column(
        db.Enum(
            "pending",
            "confirmed",
            "active",
            "completed",
            "cancelled",
            "expired",
            name="reservation_status_enum",
        ),
        nullable=False,
        default="confirmed",
        index=True,
    )
    notes = db.Column(db.String(255), nullable=True)
    cancellation_reason = db.Column(db.String(255), nullable=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    checked_in_at = db.Column(db.DateTime(timezone=True), nullable=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    cancelled_at = db.Column(db.DateTime(timezone=True), nullable=True)
    is_demo = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    user = db.relationship("User", back_populates="reservations")
    parking_area = db.relationship("ParkingArea", back_populates="reservations")
    slot = db.relationship("ParkingSlot", back_populates="reservations")
    history = db.relationship(
        "ReservationStatusHistory",
        back_populates="reservation",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_history=False, include_aadhaar=False):
        data = {
            "id": self.id,
            "reservation_code": self.reservation_code,
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else None,
            "user_email": self.user.email if self.user else None,
            "parking_area_id": self.parking_area_id,
            "parking_area_name": self.parking_area.name if self.parking_area else None,
            "parking_area_address": self.parking_area.address if self.parking_area else None,
            "slot_id": self.slot_id,
            "slot_code": self.slot.slot_code if self.slot else None,
            "floor_level": self.slot.floor_level if self.slot else None,
            "vehicle_number": self.vehicle_number,
            "aadhaar_verified": bool(self.aadhaar_masked),
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_hours": float(self.duration_hours),
            "hourly_rate": float(self.hourly_rate),
            "estimated_amount": float(self.estimated_amount),
            "currency": self.currency,
            "status": self.status,
            "notes": self.notes,
            "cancellation_reason": self.cancellation_reason,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "checked_in_at": self.checked_in_at.isoformat() if self.checked_in_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "is_demo": self.is_demo,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_aadhaar:
            data["aadhaar_masked"] = self.aadhaar_masked
        if include_history:
            data["history"] = [
                h.to_dict()
                for h in self.history.order_by(ReservationStatusHistory.changed_at.asc()).all()
            ]
        return data


class ReservationStatusHistory(db.Model):
    __tablename__ = "reservation_status_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    reservation_id = db.Column(
        db.Integer,
        db.ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    previous_status = db.Column(db.String(30), nullable=True)
    new_status = db.Column(db.String(30), nullable=False)
    changed_by = db.Column(
        db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason = db.Column(db.String(255), nullable=True)
    changed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utc_now)

    reservation = db.relationship("Reservation", back_populates="history")

    def to_dict(self):
        return {
            "id": self.id,
            "reservation_id": self.reservation_id,
            "previous_status": self.previous_status,
            "new_status": self.new_status,
            "changed_by": self.changed_by,
            "reason": self.reason,
            "changed_at": self.changed_at.isoformat() if self.changed_at else None,
        }
