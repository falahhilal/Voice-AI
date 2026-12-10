from datetime import date, datetime, time
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Appointment, CallLog
from app.schemas import AppointmentCreate, AppointmentOut, RescheduleRequest, TurnRequest
from app.services.scheduling import (
    create_appointment,
    reschedule_appointment,
    cancel_appointment,
    slot_is_available,
    SchedulingError,
)
from app.services.conversation import generate_turn

router = APIRouter(prefix="/api")


@router.get("/appointments", response_model=list[AppointmentOut])
def list_appointments(db: Session = Depends(get_db)):
    return db.query(Appointment).order_by(Appointment.appointment_at).all()


@router.get("/availability")
def availability(day: date = Query(...), db: Session = Depends(get_db)):
    slots = []
    for hour in [9, 10, 11, 12, 14, 15, 16]:
        candidate = datetime.combine(day, time(hour, 0))
        slots.append({"time": candidate.isoformat(), "available": slot_is_available(db, candidate)})
    return {"date": day.isoformat(), "slots": slots}


@router.post("/appointments", response_model=AppointmentOut, status_code=201)
def book(payload: AppointmentCreate, db: Session = Depends(get_db)):
    try:
        return create_appointment(db, payload)
    except SchedulingError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.patch("/appointments/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule(appointment_id: int, payload: RescheduleRequest, db: Session = Depends(get_db)):
    try:
        return reschedule_appointment(db, appointment_id, payload.appointment_at)
    except SchedulingError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.post("/appointments/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel(appointment_id: int, reason: str = "", db: Session = Depends(get_db)):
    try:
        return cancel_appointment(db, appointment_id, reason)
    except SchedulingError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/conversations/{appointment_id}/turn")
def conversation_turn(appointment_id: int, payload: TurnRequest, db: Session = Depends(get_db)):
    try:
        return generate_turn(db, appointment_id, payload.message)
    except SchedulingError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/conversations/{appointment_id}/history")
def conversation_history(appointment_id: int, db: Session = Depends(get_db)):
    appointment = db.get(Appointment, appointment_id)
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found.")
    calls = (db.query(CallLog)
             .filter_by(appointment_id=appointment_id)
             .order_by(CallLog.id.asc())
             .all())
    return {
        "appointment_id": appointment_id,
        "customer_name": appointment.customer_name,
        "messages": [
            {"transcript": call.transcript or "", "outcome": call.outcome}
            for call in calls
        ],
    }


@router.get("/calls")
def list_calls(db: Session = Depends(get_db)):
    return [
        {
            "id": c.id,
            "appointment_id": c.appointment_id,
            "customer_name": c.customer_name,
            "outcome": c.outcome,
            "language": c.language,
            "transcript": c.transcript,
            "created_at": c.created_at.isoformat(),
        }
        for c in db.query(CallLog).order_by(CallLog.created_at.desc()).all()
    ]


@router.get("/voice/config")
def voice_config():
    provider = settings.llm_provider.strip().lower()
    if provider == "gemini" and settings.gemini_api_key:
        active_provider = "gemini"
    elif provider == "groq" and settings.groq_api_key:
        active_provider = "groq"
    elif settings.groq_api_key:
        active_provider = "groq"
    elif settings.gemini_api_key:
        active_provider = "gemini"
    elif settings.openai_api_key:
        active_provider = "openai"
    else:
        active_provider = "local fallback"
    speech_configured = bool(settings.deepgram_api_key and settings.elevenlabs_api_key and settings.elevenlabs_voice_id)
    return {
        "llm_provider": active_provider,
        "llm_configured": active_provider != "local fallback",
        "voice_configured": speech_configured and active_provider != "local fallback",
        "deepgram_configured": bool(settings.deepgram_api_key),
        "elevenlabs_configured": bool(settings.elevenlabs_api_key and settings.elevenlabs_voice_id),
        "voice_url": settings.pipecat_voice_url,
        "voice_note": "Pipecat SmallWebRTC voice requires Deepgram, ElevenLabs, and a configured Groq or Gemini provider.",
    }
