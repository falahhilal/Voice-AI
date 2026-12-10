# AwaazDesk

AwaazDesk is a portfolio project for an Urdu-English AI appointment desk. It demonstrates appointment operations, conversational intent handling, call transcripts, and a browser-based voice interface.

## Part 1 + Part 2

Part 1 provides the FastAPI application, appointment database, scheduling endpoints, conversation simulator, and tests.

Part 2 adds:
- Groq and Gemini LLM provider configuration (Groq is the default).
- An LLM provider status endpoint.
- Browser microphone input through the Web Speech API.
- Browser speech output through speech synthesis.
- Urdu (Pakistan) and English speech-recognition language selection.

The browser voice layer is a prototype. It is not telephony, not a full-duplex streaming pipeline, and not a Pipecat/Deepgram/ElevenLabs implementation.

## Windows setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Add a Groq or Gemini API key to `.env`, then run:

```powershell
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000 and API docs at http://127.0.0.1:8000/docs.

For detailed provider and voice setup, see `docs/FREE_LLM_AND_VOICE_SETUP.md`.

## Tests

```powershell
python -m pytest -q
```

## Environment variables

- `LLM_PROVIDER`: `groq` or `gemini`
- `GROQ_API_KEY`, `GROQ_MODEL`
- `GEMINI_API_KEY`, `GEMINI_MODEL`
- `BUSINESS_NAME`, `BUSINESS_TIMEZONE`

The app falls back to deterministic local responses when no provider key is configured or the selected provider is temporarily unavailable.

## Important

Use fictional data only. The assistant handles administrative scheduling only and must not provide medical advice. Never commit `.env`.
