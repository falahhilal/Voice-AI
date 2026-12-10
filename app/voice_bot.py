"""Pipecat SmallWebRTC worker used by the browser voice desk."""
import asyncio
from typing import Any

from loguru import logger
from pipecat.frames.frames import Frame, TranscriptionFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker, ProcessorUnusablePolicy
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.runner.types import RunnerArguments
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.elevenlabs.tts import ElevenLabsTTSService
from pipecat.transports.base_transport import BaseTransport, TransportParams
from pipecat.transports.smallwebrtc.connection import SmallWebRTCConnection
from pipecat.transports.smallwebrtc.transport import SmallWebRTCTransport
from pipecat.workers.runner import WorkerRunner

from app.config import settings
from app.database import SessionLocal
from app.models import Appointment
from app.services.conversation import generate_turn
from app.services.scheduling import SchedulingError


class AppointmentConversation(FrameProcessor):
    """Pass final Deepgram turns through the same persisted desk conversation service."""

    def __init__(self, appointment_id: int):
        super().__init__()
        self.appointment_id = appointment_id

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, TranscriptionFrame) and frame.text.strip():
            reply = await asyncio.to_thread(self._respond, frame.text.strip())
            await self.push_frame(TTSSpeakFrame(text=reply), direction)
            return
        await self.push_frame(frame, direction)

    def _respond(self, text: str) -> str:
        db = SessionLocal()
        try:
            result = generate_turn(db, self.appointment_id, text)
            return result["reply"]
        except SchedulingError as exc:
            logger.warning("Voice turn could not be handled: {}", exc)
            return "I could not update that appointment. Please try again."
        except Exception:
            logger.exception("Voice turn failed")
            return "The conversation service is temporarily unavailable. Please try again."
        finally:
            db.close()


async def run_bot(transport: BaseTransport, runner_args: RunnerArguments):
    body: dict[str, Any] = getattr(runner_args, "body", {}) or {}
    try:
        appointment_id = int(body.get("appointment_id", 0))
    except (TypeError, ValueError):
        appointment_id = 0
    db = SessionLocal()
    try:
        if appointment_id <= 0 or not db.get(Appointment, appointment_id):
            raise ValueError("A valid selected appointment is required to start voice.")
    finally:
        db.close()

    stt = DeepgramSTTService(
        api_key=settings.deepgram_api_key,
        settings=DeepgramSTTService.Settings(model="nova-3", language="multi", interim_results=True),
    )
    tts = ElevenLabsTTSService(
        api_key=settings.elevenlabs_api_key,
        settings=ElevenLabsTTSService.Settings(
            voice=settings.elevenlabs_voice_id,
            model=settings.elevenlabs_model,
        ),
    )
    pipeline = Pipeline([
        transport.input(),
        stt,
        AppointmentConversation(appointment_id),
        tts,
        transport.output(),
    ])
    worker = PipelineWorker(
        pipeline,
        processor_unusable_policy=ProcessorUnusablePolicy.END,
    )
    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    await runner.add_workers(worker)

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info("Voice session ended for appointment {}", appointment_id)
        await runner.cancel()

    await runner.run()


async def bot(runner_args: RunnerArguments):
    connection: SmallWebRTCConnection = runner_args.webrtc_connection
    transport = SmallWebRTCTransport(
        webrtc_connection=connection,
        params=TransportParams(audio_in_enabled=True, audio_out_enabled=True),
    )
    await run_bot(transport, runner_args)


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
