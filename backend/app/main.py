"""
MeetMind AI - FastAPI Application Entry Point
Main server with CORS, health check, and meeting processing endpoint.
"""

import uuid
import logging
from pathlib import Path
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.pipeline import MeetingPipeline
from app.database import Database

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("meetmind")

# Initialize components
pipeline = MeetingPipeline()
db = Database()


@asynccontextmanager
async def lifespan(app):
    """Initialize models and database on startup."""
    logger.info("🧠 MeetMind AI Backend Starting...")
    db.initialize()
    logger.info("✅ Database initialized")
    logger.info(f"📦 Whisper model: {settings.WHISPER_MODEL}")
    logger.info(f"🤖 LLM provider: {settings.LLM_PROVIDER}")
    logger.info(f"🚀 Server ready at http://{settings.HOST}:{settings.PORT}")
    yield
    logger.info("🛑 MeetMind AI Backend shutting down...")


# Initialize FastAPI app
app = FastAPI(
    title="MeetMind AI",
    description="AI-powered meeting intelligence - Transcription, Diarization, and Analysis",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all for Chrome Extension
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint for the Chrome extension."""
    return {
        "status": "healthy",
        "service": "MeetMind AI",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "models": {
            "whisper": settings.WHISPER_MODEL,
            "llm_provider": settings.LLM_PROVIDER,
            "diarization": "pyannote" if settings.HF_AUTH_TOKEN else "disabled"
        }
    }


@app.post("/process-meeting")
async def process_meeting(audio: UploadFile = File(...)):
    """
    Process a meeting audio file through the complete AI pipeline.

    Pipeline: Audio → Whisper (STT) → Pyannote (Diarization) → LLM (Analysis) → JSON

    Args:
        audio: Audio file (.wav, .webm, .mp3, .ogg)

    Returns:
        JSON with transcript, minutes, summary, and sentiment
    """
    meeting_id = str(uuid.uuid4())
    logger.info(f"📥 Processing meeting {meeting_id} - File: {audio.filename}")

    # Validate file type
    allowed_types = {
        "audio/wav", "audio/wave", "audio/x-wav",
        "audio/webm", "audio/ogg", "audio/mpeg",
        "audio/mp3", "video/webm",
        "application/octet-stream"  # Chrome sometimes sends this
    }

    if audio.content_type and audio.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported audio format: {audio.content_type}. Supported: wav, webm, ogg, mp3"
        )

    # Save uploaded file
    file_ext = Path(audio.filename).suffix or ".webm"
    file_path = settings.UPLOAD_DIR / f"{meeting_id}{file_ext}"

    try:
        content = await audio.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Empty audio file")

        with open(file_path, "wb") as f:
            f.write(content)

        logger.info(f"💾 Saved audio: {file_path} ({len(content)} bytes)")

        # Run the AI pipeline
        result = await pipeline.process(str(file_path), meeting_id)

        # Save to database
        db.save_meeting(
            meeting_id=meeting_id,
            transcript=result.get("transcript", ""),
            summary=result.get("summary", ""),
            minutes_json=result.get("minutes", {}),
        )

        logger.info(f"✅ Meeting {meeting_id} processed successfully")

        return JSONResponse(content=result)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Processing failed for {meeting_id}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
    finally:
        # Clean up uploaded file
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception:
                pass


@app.get("/meetings")
async def list_meetings():
    """List all processed meetings."""
    meetings = db.get_all_meetings()
    return {"meetings": meetings}


@app.get("/meetings/{meeting_id}")
async def get_meeting(meeting_id: str):
    """Get a specific meeting by ID."""
    meeting = db.get_meeting(meeting_id)
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting
