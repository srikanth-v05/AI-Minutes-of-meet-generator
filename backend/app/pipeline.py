"""
MeetMind AI - Meeting Processing Pipeline
Orchestrates: Audio → Whisper → Pyannote → LLM → Structured Output
"""

import logging
import asyncio
from pathlib import Path

from app.config import settings
from app.modules.transcription import TranscriptionEngine
from app.modules.diarization import DiarizationEngine
from app.modules.merger import TranscriptMerger
from app.modules.llm_engine import LLMEngine

logger = logging.getLogger("meetmind.pipeline")


class MeetingPipeline:
    """
    Complete meeting processing pipeline.
    
    Flow:
        1. Audio file → Whisper (Speech-to-Text)
        2. Audio file → Pyannote (Speaker Diarization)
        3. Merge transcription + diarization → Speaker-labeled transcript
        4. Speaker transcript → LLM → Structured meeting intelligence JSON
    """

    def __init__(self):
        self.transcriber = TranscriptionEngine()
        self.diarizer = DiarizationEngine()
        self.merger = TranscriptMerger()
        self.llm = LLMEngine()
        logger.info("Pipeline initialized")

    async def process(self, audio_path: str, meeting_id: str) -> dict:
        """
        Process a meeting audio file through the complete pipeline.

        Args:
            audio_path: Path to the audio file
            meeting_id: Unique meeting identifier

        Returns:
            dict with keys: transcript, minutes, summary, sentiment
        """
        logger.info(f"🔄 Pipeline started for meeting {meeting_id}")

        # Convert audio to WAV if needed
        wav_path = await self._ensure_wav(audio_path)
        converted = wav_path != audio_path  # Track if we created a temp WAV

        try:
            # Step 1 & 2: Run transcription and diarization in parallel
            logger.info("📝 Step 1: Transcribing audio with Whisper...")
            logger.info("👥 Step 2: Running speaker diarization with Pyannote...")

            transcription_result, diarization_result = await asyncio.gather(
                asyncio.to_thread(self.transcriber.transcribe, wav_path),
                asyncio.to_thread(self.diarizer.diarize, wav_path),
                return_exceptions=True
            )

            # Handle transcription errors
            if isinstance(transcription_result, Exception):
                logger.error(f"Transcription failed: {transcription_result}")
                raise transcription_result

            # Handle diarization errors (non-fatal - fall back to single speaker)
            if isinstance(diarization_result, Exception):
                logger.warning(f"Diarization failed (using single speaker): {diarization_result}")
                diarization_result = None

            # Step 3: Merge transcription with speaker labels
            logger.info("🔗 Step 3: Merging transcript with speaker labels...")
            merged_transcript = self.merger.merge(
                transcription_result,
                diarization_result
            )

            logger.info(f"📄 Merged transcript ({len(merged_transcript)} chars)")

            # Step 4: LLM Analysis
            logger.info("🧠 Step 4: Running LLM analysis...")
            analysis = await asyncio.to_thread(
                self.llm.analyze_meeting,
                merged_transcript
            )

            # Compose final result
            result = {
                "meeting_id": meeting_id,
                "transcript": merged_transcript,
                "minutes": analysis,
                "summary": analysis.get("executive_summary", ""),
                "sentiment": analysis.get("sentiment", "Neutral")
            }

            logger.info(f"✅ Pipeline completed for meeting {meeting_id}")
            return result

        finally:
            # Clean up converted WAV file (original file is cleaned by main.py)
            if converted:
                try:
                    Path(wav_path).unlink(missing_ok=True)
                except Exception:
                    pass

    async def _ensure_wav(self, audio_path: str) -> str:
        """Convert audio to WAV format if it isn't already."""
        path = Path(audio_path)

        if path.suffix.lower() == ".wav":
            return audio_path

        # Convert using pydub
        try:
            from pydub import AudioSegment

            logger.info(f"🔄 Converting {path.suffix} to WAV...")
            audio = await asyncio.to_thread(
                AudioSegment.from_file, audio_path
            )

            wav_path = str(path.with_suffix(".wav"))
            await asyncio.to_thread(
                audio.export, wav_path, format="wav"
            )

            logger.info(f"✅ Converted to WAV: {wav_path}")
            return wav_path

        except Exception as e:
            logger.warning(f"WAV conversion failed: {e}, using original file")
            return audio_path
