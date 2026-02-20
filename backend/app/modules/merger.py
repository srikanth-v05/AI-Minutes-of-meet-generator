"""
MeetMind AI - Transcript Merger
Merges Whisper transcription segments with Pyannote speaker diarization.

Produces a clean, speaker-labeled transcript like:
    [00:00] Speaker_1: Good morning.
    [00:04] Speaker_2: Let's discuss deployment.
    [00:12] Speaker_1: Training will finish Friday.
"""

import logging

logger = logging.getLogger("meetmind.merger")


class TranscriptMerger:
    """
    Merges timestamped transcription segments with speaker diarization segments.
    
    Algorithm:
    For each transcription segment, find the speaker who spoke the most
    during that time window (by overlap duration).
    """

    def merge(
        self,
        transcription_segments: list[dict],
        diarization_segments: list[dict] | None
    ) -> str:
        """
        Merge transcription with speaker labels.

        Args:
            transcription_segments: List of {"start", "end", "text"} from Whisper
            diarization_segments: List of {"start", "end", "speaker"} from Pyannote
                                  Can be None if diarization was disabled/failed.

        Returns:
            Formatted transcript string with timestamps and speaker labels.
        """
        if not transcription_segments:
            return ""

        # If no diarization, assign all to Speaker_1
        if not diarization_segments:
            logger.info("No diarization data - assigning all to Speaker_1")
            return self._format_single_speaker(transcription_segments)

        # Merge with speaker labels
        logger.info(
            f"Merging {len(transcription_segments)} transcript segments "
            f"with {len(diarization_segments)} diarization segments"
        )

        merged_lines = []

        for seg in transcription_segments:
            # Find the best matching speaker for this segment
            speaker = self._find_speaker(
                seg["start"], seg["end"], diarization_segments
            )

            timestamp = self._format_timestamp(seg["start"])
            text = seg["text"].strip()

            if not text:
                continue

            merged_lines.append(f"[{timestamp}] {speaker}: {text}")

        result = "\n".join(merged_lines)
        logger.info(f"✅ Merged transcript: {len(merged_lines)} lines")
        return result

    def _find_speaker(
        self, start: float, end: float, diarization_segments: list[dict]
    ) -> str:
        """
        Find the speaker with the most overlap for a given time window.

        Uses maximum overlap duration to determine the best speaker match.
        """
        best_speaker = "Speaker_1"
        best_overlap = 0.0

        for d_seg in diarization_segments:
            # Calculate overlap between transcript segment and diarization segment
            overlap_start = max(start, d_seg["start"])
            overlap_end = min(end, d_seg["end"])
            overlap = max(0, overlap_end - overlap_start)

            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = d_seg["speaker"]

        return best_speaker

    def _format_single_speaker(self, segments: list[dict]) -> str:
        """Format transcript with a single speaker label."""
        lines = []
        for seg in segments:
            text = seg["text"].strip()
            if text:
                timestamp = self._format_timestamp(seg["start"])
                lines.append(f"[{timestamp}] Speaker_1: {text}")
        return "\n".join(lines)

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """Convert seconds to MM:SS format."""
        mins = int(seconds // 60)
        secs = int(seconds % 60)
        return f"{mins:02d}:{secs:02d}"
