"""
MeetMind AI - Module A: Transcription Engine
Uses OpenAI Whisper for Speech-to-Text conversion.

Output format:
[
    {"start": 0.0, "end": 2.5, "text": "Good morning."},
    {"start": 2.5, "end": 5.0, "text": "Let's discuss deployment."},
    ...
]
"""

import logging
import whisper
from app.config import settings

logger = logging.getLogger("meetmind.transcription")


class TranscriptionEngine:
    """
    Speech-to-Text engine using OpenAI Whisper.
    
    Supports model sizes: tiny, base, small, medium, large
    Lazy-loads the model on first use to save startup time.
    """

    def __init__(self):
        self._model = None
        self.model_name = settings.WHISPER_MODEL
        logger.info(f"Transcription engine configured with model: {self.model_name}")

    @property
    def model(self):
        """Lazy-load the Whisper model."""
        if self._model is None:
            logger.info(f"📥 Loading Whisper model '{self.model_name}'...")
            self._model = whisper.load_model(self.model_name)
            logger.info(f"✅ Whisper model '{self.model_name}' loaded")
        return self._model

    def transcribe(self, audio_path: str) -> list[dict]:
        """
        Transcribe an audio file to timestamped text segments.

        Args:
            audio_path: Path to WAV audio file

        Returns:
            List of dicts with keys: start, end, text
            Example:
            [
                {"start": 0.0, "end": 2.5, "text": "Good morning."},
                {"start": 2.5, "end": 5.0, "text": "Let's discuss deployment."}
            ]
        """
        logger.info(f"🎤 Transcribing: {audio_path}")

        try:
            result = self.model.transcribe(
                audio_path,
                language=None,  # Auto-detect language
                task="transcribe",
                verbose=False,
                fp16=False,  # Use FP32 for CPU compatibility
                word_timestamps=False
            )

            segments = []
            for segment in result.get("segments", []):
                segments.append({
                    "start": round(segment["start"], 2),
                    "end": round(segment["end"], 2),
                    "text": segment["text"].strip()
                })

            detected_lang = result.get("language", "unknown")
            logger.info(
                f"✅ Transcription complete: {len(segments)} segments, "
                f"language: {detected_lang}"
            )

            return segments

        except Exception as e:
            logger.error(f"❌ Transcription failed: {e}", exc_info=True)
            raise RuntimeError(f"Transcription failed: {str(e)}")
