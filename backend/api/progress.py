from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.auth import current_user
from backend.database.database import get_db
from backend.database.models import InterviewSession, Score, User
from backend.interview.question_bank import get_question_bank

router = APIRouter(prefix="/api", tags=["Progress"])
METRICS = ("technical_accuracy", "relevance", "clarity", "structure", "completeness", "communication")


def _utc(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _analytics(user_id: str, db: Session) -> dict:
    sessions = list(db.scalars(select(InterviewSession).where(InterviewSession.user_id == user_id).order_by(InterviewSession.started_at.desc())))
    completed = [row for row in sessions if row.status == "completed"]
    scores = {row.session_id: row for row in db.scalars(select(Score).join(InterviewSession, Score.session_id == InterviewSession.id).where(InterviewSession.user_id == user_id))}
    values = [score.overall for score in scores.values()]
    metric_values: dict[str, list[float]] = defaultdict(list)
    for score in scores.values():
        for name in METRICS:
            value = score.metrics.get(name)
            if isinstance(value, (int, float)):
                metric_values[name].append(float(value))
    metrics = {name: round(sum(metric_values[name]) / len(metric_values[name]), 1) if metric_values[name] else None for name in METRICS}
    practice_seconds = sum(max(0, (_utc(row.finished_at) - _utc(row.started_at)).total_seconds()) for row in completed if row.finished_at)
    session_days = sorted({_utc(row.finished_at).date() for row in completed if row.finished_at}, reverse=True)
    streak = 0
    expected = date.today()
    if session_days and session_days[0] == expected - timedelta(days=1):
        expected -= timedelta(days=1)
    for day in session_days:
        if day == expected:
            streak += 1
            expected -= timedelta(days=1)
        elif day < expected:
            break
    history = [{"id": row.id, "date": _utc(row.finished_at).isoformat(), "score": scores[row.id].overall} for row in reversed(completed) if row.id in scores]
    all_sessions = [{
        "id": row.id, "role": row.config.get("role", "Interview practice"), "interview_type": row.config.get("interview_type", "Practice"),
        "difficulty": row.config.get("difficulty"), "status": row.status, "started_at": _utc(row.started_at).isoformat(),
        "finished_at": _utc(row.finished_at).isoformat() if row.finished_at else None,
        "score": scores[row.id].overall if row.id in scores else None,
    } for row in sessions]
    readiness = round(sum(values) / len(values), 1) if values else None
    weak = [name.replace("_", " ").title() for name, value in sorted(metrics.items(), key=lambda item: item[1] if item[1] is not None else 101) if value is not None and value < 70][:4]
    bank = get_question_bank()
    daily = bank[date.today().toordinal() % len(bank)]
    return {
        "sessions_count": len(completed), "active_sessions": len(sessions) - len(completed),
        "average_score": readiness, "practice_minutes": round(practice_seconds / 60, 1), "streak": streak,
        "readiness": readiness, "metrics": metrics, "score_history": history,
        "recent_sessions": all_sessions[:8], "history_sessions": all_sessions, "daily_question": daily, "weak_areas": weak,
    }


def _plan(weak: list[str]) -> list[dict]:
    focuses = weak or ["answer structure", "technical concepts", "clear examples"]
    titles = [focuses[0], focuses[min(1, len(focuses)-1)], "technical review", "project explanation", "HR stories", "retry practice", "full mock interview"]
    return [{"day": index + 1, "title": title.title(), "tasks": [f"Practice two responses focused on {title.lower()}.", "Review the feedback and retry one answer."]} for index, title in enumerate(titles)]


@router.get("/dashboard")
def dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _analytics(user.id, db)


@router.get("/progress")
def progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    data = _analytics(user.id, db)
    data["improvement_plan"] = _plan(data["weak_areas"])
    return data


@router.get("/history")
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _analytics(user.id, db)["history_sessions"]
