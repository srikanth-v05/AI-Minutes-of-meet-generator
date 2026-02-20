"""
MeetMind AI - Module C: LLM Intelligence Engine
Analyzes meeting transcripts using LLM (Gemini or OpenAI).

Extracts: title, participants, summary, discussion points,
decisions, action items, deadlines, and sentiment.
"""

import json
import logging
from app.config import settings

logger = logging.getLogger("meetmind.llm")

# ── Master Prompt ──────────────────────────────────────────────
MASTER_PROMPT = """You are an advanced AI Meeting Intelligence System.

Analyze the following meeting transcript and generate a complete structured output.

Tasks:

1. Generate a clear and professional meeting title.
2. Identify all participants (based on speaker labels).
3. Provide an executive summary (5–8 sentences).
4. Extract key discussion points (bullet format).
5. Identify decisions made during the meeting.
6. Extract all action items:
    - Responsible person
    - Task description
    - Deadline (if mentioned, otherwise null)
7. Detect important deadlines mentioned.
8. Provide a sentiment overview of the meeting (Positive / Neutral / Tense / Mixed).

Return the response strictly in this JSON format (no markdown, no code fences):

{{
  "meeting_title": "",
  "participants": [],
  "executive_summary": "",
  "discussion_points": [],
  "decisions": [],
  "action_items": [
    {{
      "person": "",
      "task": "",
      "deadline": ""
    }}
  ],
  "deadlines": [],
  "sentiment": ""
}}

Meeting Transcript:
--------------------
{transcript}
"""

# ── Optional: Multi-step prompts for higher accuracy ───────────
PROMPT_CLEAN = """You are a transcript cleaner.

Correct grammar lightly.
Do not change meaning.
Preserve speaker labels.
Remove filler words like "um", "uh" if unnecessary.

Return only the cleaned transcript, nothing else.

Transcript:
{transcript}
"""

PROMPT_SUMMARY = """Generate the following from this meeting transcript:
1. Executive summary (max 8 sentences)
2. Key discussion points (as a JSON array of strings)
3. Overall sentiment (one of: Positive, Neutral, Tense, Mixed)

Return as JSON:
{{"executive_summary": "", "discussion_points": [], "sentiment": ""}}

Transcript:
{transcript}
"""

PROMPT_ACTIONS = """Extract the following from this meeting transcript:
1. Decisions made (as a JSON array of strings)
2. Action items (array of objects with person, task, deadline)
3. Important deadlines mentioned (as a JSON array of strings)

Return as JSON:
{{"decisions": [], "action_items": [{{"person":"","task":"","deadline":""}}], "deadlines": []}}

Transcript:
{transcript}
"""


class LLMEngine:
    """
    LLM-powered meeting analysis engine.
    
    Supports two providers:
    - Google Gemini (default)
    - OpenAI GPT
    
    Two analysis modes:
    - Single prompt (faster, uses MASTER_PROMPT)
    - Multi-prompt (more accurate, uses 3 separate prompts)
    """

    def __init__(self):
        self.provider = settings.LLM_PROVIDER.lower()
        self.multi_prompt = False  # Set to True for 3-call strategy
        self._gemini_model = None
        self._openai_client = None

        # Pre-initialize LLM client
        if self.provider == "gemini" and settings.GEMINI_API_KEY:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self._gemini_model = genai.GenerativeModel("gemini-2.0-flash")
                logger.info("LLM Engine initialized with Gemini 2.0 Flash")
            except Exception as e:
                logger.warning(f"Failed to pre-initialize Gemini: {e}")
        elif self.provider == "openai" and settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
                logger.info("LLM Engine initialized with OpenAI")
            except Exception as e:
                logger.warning(f"Failed to pre-initialize OpenAI: {e}")
        else:
            logger.info(f"LLM Engine initialized with provider: {self.provider}")

    def analyze_meeting(self, transcript: str) -> dict:
        """
        Analyze a meeting transcript and return structured intelligence.

        Args:
            transcript: Speaker-labeled meeting transcript

        Returns:
            dict with meeting_title, participants, executive_summary,
            discussion_points, decisions, action_items, deadlines, sentiment
        """
        if not transcript or len(transcript.strip()) < 10:
            logger.warning("Transcript too short for analysis")
            return self._empty_result()

        try:
            if self.multi_prompt:
                return self._analyze_multi_prompt(transcript)
            else:
                return self._analyze_single_prompt(transcript)
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}", exc_info=True)
            return self._fallback_result(transcript)

    def _analyze_single_prompt(self, transcript: str) -> dict:
        """Single master prompt analysis."""
        prompt = MASTER_PROMPT.format(transcript=transcript)
        response_text = self._call_llm(prompt)
        return self._parse_json_response(response_text)

    def _analyze_multi_prompt(self, transcript: str) -> dict:
        """Three-prompt strategy for higher accuracy."""
        # Step 1: Clean transcript
        clean_prompt = PROMPT_CLEAN.format(transcript=transcript)
        clean_transcript = self._call_llm(clean_prompt)

        # Step 2: Summary + discussion
        summary_prompt = PROMPT_SUMMARY.format(transcript=clean_transcript)
        summary_response = self._call_llm(summary_prompt)
        summary_data = self._parse_json_response(summary_response)

        # Step 3: Actions + decisions
        actions_prompt = PROMPT_ACTIONS.format(transcript=clean_transcript)
        actions_response = self._call_llm(actions_prompt)
        actions_data = self._parse_json_response(actions_response)

        # Merge results
        participants = self._extract_participants(transcript)
        result = {
            "meeting_title": self._generate_title(summary_data.get("executive_summary", "")),
            "participants": participants,
            "executive_summary": summary_data.get("executive_summary", ""),
            "discussion_points": summary_data.get("discussion_points", []),
            "decisions": actions_data.get("decisions", []),
            "action_items": actions_data.get("action_items", []),
            "deadlines": actions_data.get("deadlines", []),
            "sentiment": summary_data.get("sentiment", "Neutral")
        }
        return result

    def _call_llm(self, prompt: str) -> str:
        """Route LLM call to the configured provider."""
        if self.provider == "gemini":
            return self._call_gemini(prompt)
        elif self.provider == "openai":
            return self._call_openai(prompt)
        else:
            raise ValueError(f"Unknown LLM provider: {self.provider}")

    def _call_gemini(self, prompt: str) -> str:
        """Call Google Gemini API."""
        import google.generativeai as genai

        if not settings.GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY not configured")

        # Use pre-initialized model or create one
        if self._gemini_model is None:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            self._gemini_model = genai.GenerativeModel("gemini-2.0-flash")

        response = self._gemini_model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(
                temperature=0.3,
                max_output_tokens=4096,
            )
        )

        return response.text

    def _call_openai(self, prompt: str) -> str:
        """Call OpenAI API."""
        from openai import OpenAI

        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY not configured")

        # Use pre-initialized client or create one
        if self._openai_client is None:
            self._openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)

        response = self._openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a meeting analysis AI. Return only valid JSON."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3,
            max_tokens=4096
        )

        return response.choices[0].message.content

    def _parse_json_response(self, text: str) -> dict:
        """Parse JSON from LLM response, handling markdown code fences."""
        if not text:
            return self._empty_result()

        # Strip markdown code fences
        cleaned = text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse failed: {e}")
            # Try to find JSON object in the text
            start = cleaned.find("{")
            end = cleaned.rfind("}") + 1
            if start >= 0 and end > start:
                try:
                    return json.loads(cleaned[start:end])
                except json.JSONDecodeError:
                    pass
            logger.error("Could not parse LLM response as JSON")
            return self._empty_result()

    def _extract_participants(self, transcript: str) -> list:
        """Extract unique speaker labels from transcript."""
        import re
        speakers = set()
        for match in re.finditer(r"(Speaker_\d+):", transcript):
            speakers.add(match.group(1))
        return sorted(list(speakers))

    def _generate_title(self, summary: str) -> str:
        """Generate a short meeting title from summary."""
        if not summary:
            return "Meeting Notes"
        # Use first sentence as title base
        first_sentence = summary.split(".")[0].strip()
        if len(first_sentence) > 60:
            first_sentence = first_sentence[:57] + "..."
        return first_sentence or "Meeting Notes"

    @staticmethod
    def _empty_result() -> dict:
        """Return empty structured result."""
        return {
            "meeting_title": "Meeting Notes",
            "participants": [],
            "executive_summary": "",
            "discussion_points": [],
            "decisions": [],
            "action_items": [],
            "deadlines": [],
            "sentiment": "Neutral"
        }

    @staticmethod
    def _fallback_result(transcript: str) -> dict:
        """Generate basic result when LLM fails."""
        import re
        speakers = sorted(set(re.findall(r"(Speaker_\d+):", transcript)))
        return {
            "meeting_title": "Meeting Notes (AI analysis unavailable)",
            "participants": speakers,
            "executive_summary": "AI analysis was unavailable. Please review the raw transcript.",
            "discussion_points": [],
            "decisions": [],
            "action_items": [],
            "deadlines": [],
            "sentiment": "Neutral"
        }
