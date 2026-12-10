from datetime import datetime, timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import Appointment

ACTIVE_STATUSES = {"pending", "confirmed"}

class SchedulingError(ValueError):
    pass

def slot_is_available(db: Session, appointment_at: datetime, duration: int = 30,
                      exclude_id: int | None = None) -> bool:
    if appointment_at <= datetime.now():
        return False
    stmt = select(Appointment).where(Appointment.status.in_(ACTIVE_STATUSES))
    if exclude_id is not None:
        stmt = stmt.where(Appointment.id != exclude_id)
    requested_end = appointment_at + timedelta(minutes=duration)
    for existing in db.scalars(stmt):
        existing_end = existing.appointment_at + timedelta(minutes=existing.duration_minutes)
        if appointment_at < existing_end and existing.appointment_at < requested_end:
            return False
    return True

def create_appointment(db: Session, payload) -> Appointment:
    if not slot_is_available(db, payload.appointment_at, payload.duration_minutes):
        raise SchedulingError("That time is unavailable. Please choose another slot.")
    item = Appointment(**payload.model_dump(), status="confirmed")
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def reschedule_appointment(db: Session, appointment_id: int, new_time: datetime) -> Appointment:
    item = db.get(Appointment, appointment_id)
    if not item:
        raise SchedulingError("Appointment not found.")
    if item.status == "cancelled":
        raise SchedulingError("A cancelled appointment cannot be rescheduled.")
    if not slot_is_available(db, new_time, item.duration_minutes, exclude_id=item.id):
        raise SchedulingError("That time is unavailable. Please choose another slot.")
    item.appointment_at = new_time
    item.status = "confirmed"
    db.commit()
    db.refresh(item)
    return item

def cancel_appointment(db: Session, appointment_id: int, reason: str = "") -> Appointment:
    item = db.get(Appointment, appointment_id)
    if not item:
        raise SchedulingError("Appointment not found.")
    if item.status == "cancelled":
        return item
    item.status = "cancelled"
    if reason:
        item.notes = (item.notes + "\nCancellation reason: " + reason).strip()
    db.commit()
    db.refresh(item)
    return item
