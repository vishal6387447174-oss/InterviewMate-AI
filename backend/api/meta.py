from fastapi import APIRouter

from backend.ai.interviewer import status as ai_status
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
    return {"status": "ok", "ai": ai_status()}

