# AwaazDesk — Urdu-English AI Appointment Agent

A portfolio project demonstrating a real-time, Urdu-English conversational agent for appointment booking and management. The initial demo scenario is an appointment desk for a clinic or service business. It handles administrative scheduling only; it does not provide medical advice.

## What is included

- FastAPI application with appointment, availability, call and conversation endpoints.
- Scheduling tools with server-side validation and explicit confirmation before mutations.
- SQLite by default; PostgreSQL configuration included.
- A browser dashboard for appointments, call outcomes and a text-based conversation simulator.
- Urdu-English conversation instructions and structured intent handling.
- Tests for booking, rescheduling, cancellation and availability conflicts.
- A Pipecat integration guide and worker adapter starting point for Deepgram STT, OpenAI and ElevenLabs TTS.

**Honesty about the current MVP:** the API, database workflow and browser simulator are runnable. The Pipecat real-time audio worker is an integration starting point, not a verified end-to-end audio implementation. Complete the provider setup and validate audio transport/turn-taking against the installed Pipecat version before claiming live voice support.

## Architecture

```text
Browser dashboard / future phone transport
              |
       FastAPI application
              |
    Conversation orchestrator
       |               |
 Intent + state     Scheduling tools
       |               |
       +-------+-------+
               |
          SQLAlchemy
               |
      SQLite / PostgreSQL

Future live audio path:
Microphone/telephony -> Pipecat -> Deepgram STT
                    -> OpenAI conversation -> ElevenLabs TTS
                    -> Pipecat -> browser/telephony
```

## Quick start (Windows PowerShell)

1. Install Python 3.11 or newer.
2. Open this folder in VS Code.
3. Create and activate a virtual environment:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

4. Create your environment file:

```powershell
Copy-Item .env.example .env
```

5. Start the API:

```powershell
uvicorn app.main:app --reload
```

6. Open `http://127.0.0.1:8000` for the dashboard and `http://127.0.0.1:8000/docs` for the API docs.

The app uses SQLite and seeded demo appointments by default. No API keys are needed for the text simulator.

## Configure an LLM

Add an OpenAI API key to `.env`:

```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-4o-mini
```

The conversation service uses the LLM when a key is present. Without one, it uses a deterministic demo mode so the scheduling workflow can still be tested.

## Run tests

```powershell
pytest -q
```

## API overview

- `GET /api/appointments`
- `GET /api/availability?date=2026-12-12`
- `POST /api/appointments`
- `PATCH /api/appointments/{appointment_id}/reschedule`
- `POST /api/appointments/{appointment_id}/cancel`
- `POST /api/conversations/{appointment_id}/turn`
- `GET /api/calls`

See `/docs` for request and response schemas.

## Safety and correctness design

- The LLM never writes directly to the database.
- Scheduling changes are performed by deterministic backend services.
- A booking or reschedule requires a specific slot and explicit user agreement.
- Availability is checked again at mutation time to prevent double booking.
- The assistant must not invent prices, opening hours or availability.
- Human handoff is available when the user asks for a person or the request is unclear.
- Use synthetic customer data in demos. Do not upload real patient/customer data.

## Live voice integration

Read `docs/VOICE_INTEGRATION.md` before adding provider credentials. The intended stack is:

- Pipecat: streaming pipeline orchestration and transport
- Deepgram: speech recognition
- OpenAI: conversational reasoning and structured intent
- ElevenLabs: speech synthesis
- FastAPI: application logic and scheduling tools

Do not claim a latency target or Urdu speech accuracy until you have measured it on a representative test set.

## Suggested next milestones

1. Validate Urdu-English transcription with real consented sample recordings.
2. Finish Pipecat transport integration and browser/telephony audio path.
3. Add barge-in, interruption cancellation and silence handling.
4. Add a 100-case conversation evaluation set.
5. Measure median and p95 end-of-user-turn-to-first-audio latency.
6. Add authentication, tenant isolation and audit logging before any real deployment.

## Project positioning

Independent portfolio project inspired by appointment-management workflows. Not affiliated with Pukaar or any other company.
