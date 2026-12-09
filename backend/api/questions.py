from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.api.auth import current_user
from backend.database.database import get_db
from backend.database.models import SavedQuestion, User, as_utc
from backend.database.schemas import SaveQuestionInput
from backend.domain import InterviewQuestion

router = APIRouter(prefix="/api/questions", tags=["Saved questions"])


def public(row: SavedQuestion) -> dict:
    return {"id": row.id, "question": row.question, "collection": row.collection, "created_at": as_utc(row.created_at).isoformat()}


@router.get("/saved")
def saved_questions(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(SavedQuestion).where(SavedQuestion.user_id == user.id).order_by(SavedQuestion.created_at.desc()))
    return [public(row) for row in rows]


@router.post("/save", status_code=201)
def save_question(payload: SaveQuestionInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        question = InterviewQuestion.model_validate(payload.question).model_dump()
    except Exception as exc:
        raise HTTPException(422, "This question is incomplete and cannot be saved.") from exc
    # Allow a question in multiple collections, but avoid accidental duplicates in one.
    rows = db.scalars(select(SavedQuestion).where(SavedQuestion.user_id == user.id, SavedQuestion.collection == payload.collection))
    duplicate = next((row for row in rows if row.question.get("id") == question.get("id")), None)
    if duplicate:
        return public(duplicate)
    row = SavedQuestion(user_id=user.id, question=question, collection=payload.collection.strip())
    db.add(row)
    db.commit()
    db.refresh(row)
    return public(row)


@router.delete("/saved/{saved_id}")
def delete_saved(saved_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(SavedQuestion).where(SavedQuestion.id == saved_id, SavedQuestion.user_id == user.id))
    if not row:
        raise HTTPException(404, "Saved question not found.")
    db.delete(row)
    db.commit()
    return {"ok": True}
