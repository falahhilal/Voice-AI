# Free LLM and browser voice setup

## LLM provider

AwaazDesk supports Groq and Gemini through their OpenAI-compatible APIs.

### Option A: Groq (default)

1. Create an account at https://console.groq.com/
2. Create an API key in the Groq console.
3. Open the project's `.env` file.
4. Set:

```env
LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

### Option B: Gemini

1. Create an API key in Google AI Studio: https://aistudio.google.com/app/apikey
2. In `.env`, set:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Only one provider is needed. Restart the FastAPI server after changing `.env`.
Free-tier quotas, model availability, and regional access can change. Check the provider console for current limits. Never commit `.env` or share API keys.

If no supported key is configured, the app uses its deterministic local fallback so the demo remains usable.

## Voice mode

Streaming voice uses Pipecat SmallWebRTC, Deepgram STT, and ElevenLabs TTS.
Configure their environment variables and start the separate runner using the
steps in [VOICE_INTEGRATION.md](VOICE_INTEGRATION.md). The text conversation
desk remains available without speech credentials.

## Verify

1. Start the app with `uvicorn app.main:app --reload`.
2. Open http://127.0.0.1:8000.
3. Check the status line for the selected conversation provider.
4. Select an appointment.
5. For text, enter a message and select **Send**. For voice, configure the services and start the Pipecat runner.
7. Run `python -m pytest -q`.

## Privacy and demo safety

Use fictional appointment records only. This is an administrative scheduling demo, not a medical assistant. Do not enter patient records, payment details, or other sensitive information.
