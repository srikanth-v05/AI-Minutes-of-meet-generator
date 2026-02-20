"""
MeetMind AI - Module B: Speaker Diarization Engine
Uses pyannote.audio for identifying who spoke when.

Output format:
[
    {"start": 0.0, "end": 2.5, "speaker": "Speaker_1"},
    {"start": 2.5, "end": 5.0, "speaker": "Speaker_2"},
    ...
]
"""

import logging
from app.config import settings

logger = logging.getLogger("meetmind.diarization")


class DiarizationEngine:
    """
    Speaker diarization using pyannote.audio.
    
    Requires a Hugging Face authentication token with access to
    pyannote/speaker-diarization-3.1 model.
    
    Falls back gracefully if HF token is not configured.
    """

    def __init__(self):
        self._pipeline = None
        self.enabled = bool(settings.HF_AUTH_TOKEN)
        if not self.enabled:
            logger.warning(
                "⚠️ Speaker diarization DISABLED - No HF_AUTH_TOKEN configured. "
                "All speech will be attributed to a single speaker."
            )
        else:
            logger.info("Diarization engine configured with pyannote.audio")

    @property
    def pipeline(self):
        """Lazy-load the pyannote diarization pipeline."""
        if self._pipeline is None and self.enabled:
            try:
                from pyannote.audio import Pipeline as PyannotePipeline

                logger.info("📥 Loading pyannote speaker diarization model...")
                self._pipeline = PyannotePipeline.from_pretrained(
                    "pyannote/speaker-diarization-3.1",
                    token=settings.HF_AUTH_TOKEN
                )
                logger.info("✅ Pyannote diarization model loaded")
            except Exception as e:
                logger.error(f"❌ Failed to load pyannote model: {e}")
                self.enabled = False
                return None
        return self._pipeline

    def diarize(self, audio_path: str) -> list[dict] | None:
        """
        Perform speaker diarization on an audio file.

        Args:
            audio_path: Path to WAV audio file

        Returns:
            List of dicts with keys: start, end, speaker
            Returns None if diarization is disabled or fails.
            
            Example:
            [
                {"start": 0.0, "end": 2.5, "speaker": "Speaker_1"},
                {"start": 2.5, "end": 5.0, "speaker": "Speaker_2"}
            ]
        """
        if not self.enabled:
            logger.info("Diarization skipped (disabled)")
            return None

        logger.info(f"👥 Diarizing: {audio_path}")

        try:
            pipe = self.pipeline
            if pipe is None:
                return None

            # Run diarization
            diarization = pipe(audio_path)

            # Convert to list of segments
            segments = []
            speaker_map = {}  # Map internal IDs to clean labels
            speaker_count = 0

            for turn, _, speaker in diarization.itertracks(yield_label=True):
                # Map speaker IDs to clean labels
                if speaker not in speaker_map:
                    speaker_count += 1
                    speaker_map[speaker] = f"Speaker_{speaker_count}"

                segments.append({
                    "start": round(turn.start, 2),
                    "end": round(turn.end, 2),
                    "speaker": speaker_map[speaker]
                })

            logger.info(
                f"✅ Diarization complete: {len(segments)} segments, "
                f"{speaker_count} speakers detected"
            )

            return segments

        except Exception as e:
            logger.error(f"❌ Diarization failed: {e}", exc_info=True)
            return None
