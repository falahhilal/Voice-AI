import json
import logging
from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Appointment, CallLog
from app.services.scheduling import cancel_appointment, SchedulingError

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are AwaazDesk, an intelligent appointment-desk assistant for {business}.
You are speaking directly with {customer}, who has an appointment with these details:
{appointment}

CONVERSATION RULES:
- Understand the customer's actual latest request. Do not repeat appointment details
  unless they ask about the appointment time, date, service, or confirmation.
- Answer questions naturally and relevantly. You can answer general questions about
  the appointment desk, explain booking/rescheduling/cancellation, and ask clarifying
  questions when required.
- You can only perform actions supported by the application. Never claim that an
  appointment was booked, moved, or cancelled unless the backend confirms it.
- For rescheduling, ask for the desired date and time if missing. Do not invent slots.
- Before cancellation, ask for explicit confirmation.
- If the customer asks for a human, set human_handoff=true and acknowledge the request.
- This is an administrative appointment desk. Do not give medical advice or diagnose.
- Keep replies concise and suitable for speaking aloud.

LANGUAGE RULE (IMPORTANT):
Reply in the same language and writing style as the customer's latest message:
1. If the customer writes in English, reply in natural English.
2. If the customer writes Urdu in Urdu/Arabic script, reply in Urdu script.
3. If the customer writes Roman Urdu, reply in Roman Urdu.
4. If the message mixes English and Urdu, naturally mirror that mix.
Do not always use Roman Urdu. Do not translate the customer's language unless asked.

Return one valid JSON object with keys:
reply, intent, needs_confirmation, requested_datetime, reason, human_handoff.
intent must be one of info, confirm, reschedule, cancel, callback, human_handoff, unclear.
requested_datetime must be ISO-8601 or null.
"""


def _fallback(message: str, appointment: Appointment) -> dict:
    """A transparent offline fallback; it does not pretend to be an LLM."""
    lower = message.lower()
    if any(x in lower for x in ["human", "representative", "person", "agent", "operator", "انسان", "نمائندہ"]):
        reply = "I can pass your request to a team member." if message.isascii() else "میں آپ کی درخواست ٹیم کے کسی رکن تک پہنچا سکتی ہوں۔"
        return {"reply": reply, "intent": "human_handoff", "needs_confirmation": False,
                "requested_datetime": None, "reason": "", "human_handoff": True}
    if any(x in lower for x in ["cancel", "cancel kar", "نہیں آنا", "منسوخ"]):
        reply = "Do you want me to cancel this appointment? Please confirm." if message.isascii() else "کیا آپ یہ اپائنٹمنٹ منسوخ کرنا چاہتے ہیں؟ براہِ کرم تصدیق کر دیں۔"
        return {"reply": reply, "intent": "cancel", "needs_confirmation": True,
                "requested_datetime": None, "reason": "Customer requested cancellation", "human_handoff": False}
    if any(x in lower for x in ["reschedule", "change the time", "change my appointment", "وقت بدل", "تاریخ بدل"]):
        reply = "Sure. What date and time would you prefer?" if message.isascii() else "ضرور۔ آپ کون سی تاریخ اور وقت چاہتے ہیں؟"
        return {"reply": reply, "intent": "reschedule", "needs_confirmation": False,
                "requested_datetime": None, "reason": "", "human_handoff": False}
    if any(x in lower for x in ["time", "when", "appointment kab", "kab hai", "وقت", "کب ہے"]):
        reply = f"Your {appointment.service} appointment is scheduled for {appointment.appointment_at:%d %b, %I:%M %p}."
        if not message.isascii():
            reply = f"آپ کی {appointment.service} اپائنٹمنٹ {appointment.appointment_at:%d %b، %I:%M %p} پر ہے۔"
        return {"reply": reply, "intent": "info", "needs_confirmation": False,
                "requested_datetime": None, "reason": "", "human_handoff": False}
    reply = ("The AI provider is not responding right now. Please check your Groq/Gemini "
             "API key, model name, and free-tier quota. You can still test the scheduling "
             "features, but general conversation requires a working LLM key.")
    if not message.isascii():
        reply = ("اس وقت AI سروس جواب نہیں دے رہی۔ براہِ کرم Groq یا Gemini کی API key، "
                 "model name اور free-tier quota چیک کریں۔")
    return {"reply": reply, "intent": "unclear", "needs_confirmation": False,
            "requested_datetime": None, "reason": "", "human_handoff": False}


def _llm_client():
    provider = settings.llm_provider.strip().lower()
    if provider == "gemini" and settings.gemini_api_key:
        return (OpenAI(api_key=settings.gemini_api_key,
                       base_url="https://generativelanguage.googleapis.com/v1beta/openai/"),
                settings.gemini_model, "gemini")
    if provider == "groq" and settings.groq_api_key:
        return (OpenAI(api_key=settings.groq_api_key,
                       base_url="https://api.groq.com/openai/v1"),
                settings.groq_model, "groq")
    if settings.groq_api_key:
        return (OpenAI(api_key=settings.groq_api_key,
                       base_url="https://api.groq.com/openai/v1"),
                settings.groq_model, "groq")
    if settings.gemini_api_key:
        return (OpenAI(api_key=settings.gemini_api_key,
                       base_url="https://generativelanguage.googleapis.com/v1beta/openai/"),
                settings.gemini_model, "gemini")
    if settings.openai_api_key:
        return OpenAI(api_key=settings.openai_api_key), settings.openai_model, "openai"
    return None, None, "fallback"


def _history_messages(transcript: str | None) -> list[dict]:
    """Convert the stored transcript into chat messages for LLM context."""
    messages = []
    for line in (transcript or "").splitlines():
        if line.startswith("Customer: "):
            messages.append({"role": "user", "content": line[len("Customer: "):]})
        elif line.startswith("Agent: "):
            messages.append({"role": "assistant", "content": line[len("Agent: "):]})
    return messages[-12:]


def generate_turn(db: Session, appointment_id: int, message: str) -> dict:
    appointment = db.get(Appointment, appointment_id)
    if not appointment:
        raise SchedulingError("Appointment not found.")

    call = (db.query(CallLog)
            .filter_by(appointment_id=appointment_id)
            .order_by(CallLog.id.desc())
            .first())
    if not call:
        call = CallLog(appointment_id=appointment_id,
                       customer_name=appointment.customer_name)
        db.add(call)
        db.flush()

    previous_transcript = call.transcript or ""
    previous_history = _history_messages(previous_transcript)
    pending_cancel_confirmation = (
        "Please confirm cancellation" in previous_transcript
        or "براہِ کرم تصدیق" in previous_transcript
    )

    appointment_context = {
        "id": appointment.id,
        "customer_name": appointment.customer_name,
        "service": appointment.service,
        "appointment_at": appointment.appointment_at.isoformat(),
        "status": appointment.status,
    }

    result = None
    provider_error = False
    client, model, provider = _llm_client()
    if client:
        try:
            completion = client.chat.completions.create(
                model=model,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT.format(
                        business=settings.business_name,
                        customer=appointment.customer_name,
                        appointment=json.dumps(appointment_context, ensure_ascii=False),
                    )},
                    *previous_history,
                    {"role": "user", "content": message},
                ],
                temperature=0.35,
            )
            content = completion.choices[0].message.content
            result = json.loads(content) if content else None
            if not isinstance(result, dict) or not result.get("reply"):
                result = None
        except Exception:
            logger.exception("LLM request failed using provider %s and model %s", provider, model)
            provider_error = True
    else:
        provider_error = True

    if not result:
        result = _fallback(message, appointment)

    intent = result.get("intent", "unclear")
    action_result = None
    affirmative = message.strip().lower() in {
        "yes", "yes please", "haan", "jee", "jee haan", "bilkul", "ہاں", "جی"
    }
    if pending_cancel_confirmation and affirmative and intent in {"cancel", "confirm", "info", "unclear"}:
        try:
            updated = cancel_appointment(
                db, appointment_id, "Customer explicitly confirmed cancellation"
            )
            action_result = {"status": "success", "appointment_status": updated.status}
            intent = "cancel"
            result["reply"] = (
                "Your appointment has been cancelled."
                if message.isascii() else "آپ کی اپائنٹمنٹ منسوخ کر دی گئی ہے۔"
            )
        except SchedulingError as exc:
            action_result = {"status": "error", "message": str(exc)}

    reply = result.get("reply", "Could you please say that again?")
    call.transcript = (previous_transcript + f"\nCustomer: {message}\nAgent: {reply}").strip()
    if result.get("human_handoff"):
        call.outcome = "human_handoff"
    elif action_result and action_result.get("status") == "success":
        call.outcome = "cancelled"

    db.commit()
    db.refresh(appointment)

    return {
        "reply": reply,
        "intent": intent,
        "needs_confirmation": result.get("needs_confirmation", False),
        "human_handoff": result.get("human_handoff", False),
        "action_result": action_result,
        "appointment_status": appointment.status,
        "provider": provider,
        "provider_error": provider_error,
    }
