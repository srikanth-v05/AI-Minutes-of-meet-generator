"""
MeetMind AI - Database Module
SQLite database for storing processed meeting data.

Schema:
    meetings (
        id          TEXT PRIMARY KEY,
        transcript  TEXT,
        summary     TEXT,
        minutes_json TEXT (JSON),
        created_at  TEXT (ISO timestamp)
    )
"""

import json
import sqlite3
import logging
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings

logger = logging.getLogger("meetmind.database")


class Database:
    """SQLite database for meeting persistence."""

    def __init__(self):
        # Extract path from SQLite URL
        db_url = settings.DATABASE_URL
        if db_url.startswith("sqlite:///"):
            self.db_path = db_url.replace("sqlite:///", "")
        else:
            self.db_path = "meetmind.db"

        # Resolve relative path
        if not Path(self.db_path).is_absolute():
            self.db_path = str(Path(__file__).parent.parent / self.db_path)

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def initialize(self):
        """Create the database tables if they don't exist."""
        conn = self._get_connection()
        try:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS meetings (
                    id TEXT PRIMARY KEY,
                    transcript TEXT,
                    summary TEXT,
                    minutes_json TEXT,
                    created_at TEXT
                )
            """)
            conn.commit()
            logger.info(f"📦 Database ready at {self.db_path}")
        except Exception as e:
            logger.error(f"Database initialization failed: {e}")
            raise
        finally:
            conn.close()

    def save_meeting(
        self,
        meeting_id: str,
        transcript: str,
        summary: str,
        minutes_json: dict
    ):
        """Save a processed meeting to the database."""
        conn = self._get_connection()
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO meetings (id, transcript, summary, minutes_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    meeting_id,
                    transcript,
                    summary,
                    json.dumps(minutes_json),
                    datetime.now(timezone.utc).isoformat()
                )
            )
            conn.commit()
            logger.info(f"💾 Meeting {meeting_id} saved to database")
        except Exception as e:
            logger.error(f"Failed to save meeting: {e}")
            raise
        finally:
            conn.close()

    def get_meeting(self, meeting_id: str) -> dict | None:
        """Retrieve a meeting by ID."""
        conn = self._get_connection()
        try:
            row = conn.execute(
                "SELECT * FROM meetings WHERE id = ?", (meeting_id,)
            ).fetchone()

            if row:
                return {
                    "id": row["id"],
                    "transcript": row["transcript"],
                    "summary": row["summary"],
                    "minutes": json.loads(row["minutes_json"]) if row["minutes_json"] else {},
                    "created_at": row["created_at"]
                }
            return None
        finally:
            conn.close()

    def get_all_meetings(self) -> list[dict]:
        """Retrieve all meetings, ordered by creation date."""
        conn = self._get_connection()
        try:
            rows = conn.execute(
                "SELECT id, summary, created_at FROM meetings ORDER BY created_at DESC"
            ).fetchall()

            return [
                {
                    "id": row["id"],
                    "summary": row["summary"],
                    "created_at": row["created_at"]
                }
                for row in rows
            ]
        finally:
            conn.close()
