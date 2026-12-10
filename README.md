# AwaazDesk

AwaazDesk is a portfolio project for an Urdu-English appointment desk. It demonstrates appointment operations, conversational intent handling, call transcripts, and browser-based text and voice conversations.

## Part 1 + Part 2

Part 1 provides the FastAPI application, appointment database, scheduling endpoints, conversation simulator, and tests.

The application supports Groq and Gemini conversation providers, text conversation, and an optional streaming voice session using Pipecat SmallWebRTC, Deepgram STT, and ElevenLabs TTS. Voice uses a separate Pipecat runner and does not require a phone service or Daily account.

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
To enable streaming voice, configure the Deepgram and ElevenLabs settings and start the Pipecat runner as described in `docs/VOICE_INTEGRATION.md`.

## Tests

```powershell
python -m pytest -q
```

## Environment variables

- `LLM_PROVIDER`: `groq` or `gemini`
- `GROQ_API_KEY`, `GROQ_MODEL`
- `GEMINI_API_KEY`, `GEMINI_MODEL`
- `DEEPGRAM_API_KEY`
- `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_MODEL`
- `PIPECAT_VOICE_URL` (defaults to `http://127.0.0.1:7860/start`)
- `BUSINESS_NAME`, `BUSINESS_TIMEZONE`

The app falls back to deterministic local responses when no conversation provider key is configured or the selected provider is temporarily unavailable. Text mode remains available if voice credentials are missing.

## Important

Use fictional data only. The assistant handles administrative scheduling only and must not provide medical advice. Never commit `.env`.
