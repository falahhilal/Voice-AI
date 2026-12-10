import json
from openai import OpenAI
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Appointment, CallLog
from app.services.scheduling import cancel_appointment, SchedulingError


SYSTEM_PROMPT = """
You are the appointment desk voice assistant for {business}.
Speak naturally in Pakistani Urdu-English (Urdish). Match the customer's language.
Keep spoken replies short, warm, and conversational. Use simple language.
Never invent availability, prices, timings, or claim an action succeeded unless a
backend tool result confirms it.
You handle administrative scheduling only; do not provide medical advice.
A reschedule or cancellation must be based on a clear, explicit customer request.
If the request is unclear, ask one concise clarification. If the customer asks for
a human, agree and mark human_handoff.
Return one valid JSON object with keys: reply, intent, needs_confirmation,
requested_datetime, reason, human_handoff.
intent must be one of info, confirm, reschedule, cancel, callback, human_handoff, unclear.
requested_datetime must be ISO-8601 or null.
Appointment context: {appointment}
"""


def _fallback(message: str, appointment: Appointment) -> dict:
    lower = message.lower()
    if any(x in lower for x in ["human", "representative", "insaan", "person", "agent"]):
        return {
            "reply": "Bilkul, main aapki request team ko forward kar deti hoon.",
            "intent": "human_handoff", "needs_confirmation": False,
            "requested_datetime": None, "reason": "", "human_handoff": True,
        }
    if any(x in lower for x in ["cancel", "nahi chahiye", "cancel kar"]):
        return {
            "reply": "Kya aap confirm kar rahe hain ke appointment cancel karni hai?",
            "intent": "cancel", "needs_confirmation": True,
            "requested_datetime": None, "reason": "Customer requested cancellation",
            "human_handoff": False,
        }
    if any(x in lower for x in ["reschedule", "change", "shift", "kal", "saturday", "friday", "time change"]):
        return {
            "reply": "Zaroor. Aap apni preferred date aur time bata dein. Main availability check karungi.",
            "intent": "reschedule", "needs_confirmation": False,
            "requested_datetime": None, "reason": "", "human_handoff": False,
        }
    if any(x in lower for x in ["confirm", "haan", "jee", "yes"]):
        return {
            "reply": "Shukriya. Aapki appointment already confirmed hai.",
            "intent": "confirm", "needs_confirmation": False,
            "requested_datetime": None, "reason": "", "human_handoff": False,
        }
    return {
        "reply": f"Jee, aapki {appointment.service} appointment "
                 f"{appointment.appointment_at:%d %b, %I:%M %p} par hai. Main kis tarah help kar sakti hoon?",
        "intent": "info", "needs_confirmation": False,
        "requested_datetime": None, "reason": "", "human_handoff": False,
    }


def _llm_client():
    """Return an OpenAI-compatible client for the selected provider."""
    provider = settings.llm_provider.strip().lower()

    if provider == "gemini" and settings.gemini_api_key:
        return (
            OpenAI(
                api_key=settings.gemini_api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            settings.gemini_model,
            "gemini",
        )

    if provider == "groq" and settings.groq_api_key:
        return (
            OpenAI(
                api_key=settings.groq_api_key,
                base_url="https://api.groq.com/openai/v1",
            ),
            settings.groq_model,
            "groq",
        )

    # Backwards compatibility with Part 1's optional OpenAI configuration.
    if settings.openai_api_key:
        return OpenAI(api_key=settings.openai_api_key), settings.openai_model, "openai"

    # If the preferred provider has no key, use the other configured free provider.
    if settings.groq_api_key:
        return (
            OpenAI(api_key=settings.groq_api_key, base_url="https://api.groq.com/openai/v1"),
            settings.groq_model,
            "groq",
        )
    if settings.gemini_api_key:
        return (
            OpenAI(
                api_key=settings.gemini_api_key,
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
            ),
            settings.gemini_model,
            "gemini",
        )
    return None, None, "fallback"


def generate_turn(db: Session, appointment_id: int, message: str) -> dict:
    appointment = db.get(Appointment, appointment_id)
    if not appointment:
        raise SchedulingError("Appointment not found.")

    context = {
        "id": appointment.id,
        "customer": appointment.customer_name,
        "service": appointment.service,
        "datetime": appointment.appointment_at.isoformat(),
        "status": appointment.status,
    }

    prior_call = (
        db.query(CallLog)
        .filter_by(appointment_id=appointment_id)
        .order_by(CallLog.id.desc())
        .first()
    )
    pending_cancel_confirmation = bool(
        prior_call
        and "Kya aap confirm kar rahe hain ke appointment cancel karni hai?"
        in (prior_call.transcript or "")
    )

    result = None
    client, model, _provider_used = _llm_client()
    if client:
        try:
            completion = client.chat.completions.create(
                model=model,
                response_format={"type": "json_object"},
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT.format(
                            business=settings.business_name,
                            appointment=json.dumps(context),
                        ),
                    },
                    {"role": "user", "content": message},
                ],
                temperature=0.2,
            )
            content = completion.choices[0].message.content
            result = json.loads(content) if content else None
            if not isinstance(result, dict) or not result.get("reply"):
                result = None
        except Exception:
            # Keep the appointment desk usable if a free-tier provider is unavailable,
            # rate-limited, or returns an unexpected response.
            result = None

    if not result:
        result = _fallback(message, appointment)

    action_result = None
    intent = result.get("intent")
    affirmative = message.strip().lower() in {
        "yes", "yes please", "haan", "jee", "jee haan", "bilkul"
    }

    # Cancellation only executes on an affirmative turn after explicit confirmation.
    if pending_cancel_confirmation and affirmative:
        try:
            updated = cancel_appointment(
                db, appointment_id, "Customer explicitly confirmed cancellation"
            )
            action_result = {"status": "success", "appointment_status": updated.status}
            intent = "cancel"
            result["reply"] = "Theek hai, aapki appointment cancel kar di gayi hai."
        except SchedulingError as exc:
            action_result = {"status": "error", "message": str(exc)}

    reply = result.get("reply", "Maazrat, kya aap dobara bata sakte hain?")
    call = (
        db.query(CallLog)
        .filter_by(appointment_id=appointment_id)
        .order_by(CallLog.id.desc())
        .first()
    )
    if not call:
        call = CallLog(
            appointment_id=appointment_id,
            customer_name=appointment.customer_name,
        )
        db.add(call)

    call.transcript = (
        (call.transcript or "") + f"\nCustomer: {message}\nAgent: {reply}"
    ).strip()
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
    }
