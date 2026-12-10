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

The dashboard uses the browser's Web Speech API:
- Speech recognition converts the user's voice into text.
- The text is sent to the AwaazDesk FastAPI backend and processed by the selected LLM.
- Browser speech synthesis reads the assistant's reply aloud.

This keeps the initial voice demo free of separate speech API credentials. Browser voice support and Urdu voice quality vary by browser, operating system, and installed voices. Chrome desktop is recommended. Speech recognition may transmit audio to the browser vendor's speech service; do not use real customer or sensitive personal data in this demo.

This is a browser-based voice prototype. It is not a telephony system, does not place or receive phone calls, and is not yet a Pipecat/Deepgram/ElevenLabs streaming pipeline. The microphone recognition is a single-turn browser interaction rather than a full-duplex, low-latency audio stream.

## Verify

1. Start the app with `uvicorn app.main:app --reload`.
2. Open http://127.0.0.1:8000.
3. Check the status line for the selected LLM provider.
4. Select an appointment.
5. Press **Start speaking**, speak a short test message, and wait for the response.
6. If speech recognition is unavailable, type into the message box.
7. Run `python -m pytest -q`.

## Privacy and demo safety

Use fictional appointment records only. This is an administrative scheduling demo, not a medical assistant. Do not enter patient records, payment details, or other sensitive information.
