"""Environment-only application configuration; secrets never reach the browser."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{(ROOT / 'interviewmate.db').as_posix()}")
COOKIE_NAME = "interviewmate_session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
SESSION_DAYS = 14
CORS_ORIGINS = [value.strip() for value in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if value.strip()]
MAX_RESUME_BYTES = 5 * 1024 * 1024
DEFAULT_SETTINGS = {"theme": "light", "voice_enabled": True, "volume": 0.8, "save_transcript": False, "timed_practice": False, "microphone_id": ""}

