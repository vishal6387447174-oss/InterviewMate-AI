"""Vercel serverless ASGI entrypoint for InterviewMate AI."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.database.database import init_db  # noqa: E402
from backend.main import app  # noqa: E402

init_db()
