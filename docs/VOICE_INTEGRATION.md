# Browser voice

Voice sessions use Pipecat's SmallWebRTC transport, Deepgram's streaming Nova
transcription, the existing Groq/Gemini conversation service, and streaming
ElevenLabs speech. The dashboard sends only the selected appointment ID to the
Pipecat session; transcripts and operations remain in the existing FastAPI
database service.

## Configure

Copy the voice settings from `.env.example` into `.env` and set:

```env
DEEPGRAM_API_KEY=
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
ELEVENLABS_MODEL=eleven_flash_v2_5
```

Also configure `GROQ_API_KEY` or `GEMINI_API_KEY`. Voice stays disabled unless
all speech settings and one conversation provider are configured. The text
desk works without voice credentials.

## Run

Install `requirements.txt`, then run both local processes in separate terminals:

```powershell
uvicorn app.main:app --reload
python -m app.voice_bot -t webrtc
```

Open the dashboard at `http://127.0.0.1:8000`. SmallWebRTC's development
runner listens on port 7860 by default; set `PIPECAT_VOICE_URL` if it runs
elsewhere. For browsers outside the local machine, use HTTPS and configure
reachable STUN/TURN servers as needed.

Pipecat uses its current `SmallWebRTCTransport` and worker runner. Deepgram
transcribes multilingual streaming audio (`language=multi`); ElevenLabs uses
the configured voice and model. Starting a session requires a valid selected
appointment. The dashboard refreshes that appointment's saved transcript while
voice is active. Scheduling actions still go through the existing backend and
must be confirmed before they are finalized.
