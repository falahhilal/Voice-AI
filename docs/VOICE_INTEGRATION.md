# Pipecat voice integration plan

The core application in this repository is runnable without voice-provider credentials. This document describes the next integration layer. Pipecat's APIs and provider package names can evolve, so pin and verify a compatible Pipecat release before implementing the worker.

## Provider responsibilities

- Pipecat: transport, frame routing, pipeline lifecycle and interruption flow.
- Deepgram: streaming STT. Validate its Urdu and Urdu-English code-switching performance with your own samples.
- OpenAI: conversation response and structured intent.
- ElevenLabs: streaming TTS. Test Urdu pronunciation and code-switching before choosing a voice.

## Required pipeline behaviour

1. Receive browser or telephony audio over a supported real-time transport.
2. Run VAD and streaming STT.
3. Send completed user turns to the conversation engine.
4. Stream generated text/audio rather than waiting for a full response.
5. Cancel the current TTS task when the customer barges in.
6. Handle silence, disconnects and low-confidence recognition.
7. Persist the final transcript and outcome through the FastAPI service.

## Suggested environment additions

```env
DEEPGRAM_API_KEY=
ELEVENLABS_API_KEY=
DAILY_API_KEY=
```

## Implementation order

1. Start with a Pipecat example for the selected transport and confirm microphone-to-speaker audio.
2. Add Deepgram streaming STT and inspect partial/final transcript events.
3. Add the LLM service with a short Urdu-English system prompt.
4. Add ElevenLabs TTS and test first-audio latency.
5. Add VAD, turn-end detection and barge-in cancellation.
6. Connect scheduling tools through authenticated internal service calls.
7. Add call lifecycle events and transcript persistence.

Do not put provider API keys in frontend JavaScript. Keep them in server-side environment variables.

## Acceptance checklist

- [ ] Urdu utterances are transcribed and understood.
- [ ] English and mixed-language turns work.
- [ ] Customer can interrupt the agent.
- [ ] Agent stops speaking promptly after interruption.
- [ ] Silence and disconnects end safely.
- [ ] No appointment mutation occurs without explicit customer agreement.
- [ ] Availability is checked again immediately before booking/rescheduling.
- [ ] Transcript and final outcome are persisted.
- [ ] Median and p95 latency are measured over repeatable tests.
