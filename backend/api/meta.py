from fastapi import APIRouter
from fastapi.responses import JSONResponse

from backend.ai.interviewer import status as ai_status
from backend.database.database import check_db_connection
from backend.interview.question_bank import DIFFICULTIES, ROLES, STYLES, TOPICS

router = APIRouter(prefix="/api", tags=["Application"])


@router.get("/config")
def application_config():
    return {
        "interview_types": ["HR", "Technical", "Coding", "Resume", "Full Mock"],
        "roles": ROLES,
        "difficulties": DIFFICULTIES,
        "topics": TOPICS,
        "company_styles": STYLES,
        "feedback_modes": ["practice", "interview"],
        "question_counts": [3, 5, 8, 10, 15, 20],
        "ai": ai_status(),
    }


@router.get("/health")
def health():
    db_status = check_db_connection()
    payload = {"status": "ok" if db_status["status"] == "ok" else "error", "database": db_status, "ai": ai_status()}
    if db_status["status"] != "ok":
        return JSONResponse(status_code=503, content=payload)
    return payload

