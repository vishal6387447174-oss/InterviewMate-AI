"""Environment-only application configuration; secrets never reach the browser."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env.local")
load_dotenv(ROOT / ".env")


def _normalize_database_url(url: str) -> str:
    cleaned = url.strip()
    if cleaned.startswith("postgres://"):
        return cleaned.replace("postgres://", "postgresql://", 1)
    return cleaned


IS_VERCEL = os.getenv("VERCEL") == "1" or bool(os.getenv("VERCEL_ENV"))
DEFAULT_DB_PATH = Path("/tmp/interviewmate.db") if IS_VERCEL else (ROOT / "interviewmate.db")
_raw_database_url = (
    os.getenv("DATABASE_URL")
    or os.getenv("DATABASE_URL_POOLED")
    or os.getenv("POSTGRES_URL")
    or os.getenv("POSTGRES_PRISMA_URL")
    or ""
).strip() or f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"
DATABASE_URL = _normalize_database_url(_raw_database_url)
_raw_direct_url = (
    os.getenv("DATABASE_URL_UNPOOLED")
    or os.getenv("POSTGRES_URL_NON_POOLING")
    or DATABASE_URL
)
DIRECT_DATABASE_URL = _normalize_database_url(_raw_direct_url)
COOKIE_NAME = "interviewmate_session"
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "true" if IS_VERCEL else "false").lower() == "true"
SESSION_DAYS = 14
_default_cors = ["http://localhost:5173", "http://127.0.0.1:5173"]
for _vercel_host in (os.getenv("VERCEL_URL"), os.getenv("VERCEL_PROJECT_PRODUCTION_URL")):
    if _vercel_host:
        _default_cors.append(f"https://{_vercel_host}")
CORS_ORIGINS = [value.strip() for value in os.getenv("CORS_ORIGINS", ",".join(_default_cors)).split(",") if value.strip()]
MAX_RESUME_BYTES = 5 * 1024 * 1024
DEFAULT_SETTINGS = {"theme": "light", "voice_enabled": True, "volume": 0.8, "save_transcript": False, "timed_practice": False, "microphone_id": ""}

