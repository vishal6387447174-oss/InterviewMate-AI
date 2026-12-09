from datetime import timedelta
from pathlib import PurePosixPath
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from backend.api.auth import current_user
from backend.config import MAX_RESUME_BYTES
from backend.database.database import get_db
from backend.database.models import Resume, TemporaryResume, User, uid, utcnow
from backend.resume.resume_parser import parse_resume

router = APIRouter(prefix="/api/resume", tags=["Resumes"])
TEMP_TTL = 86400


def prune_temporary_resumes(db: Session) -> None:
    db.execute(delete(TemporaryResume).where(TemporaryResume.expires_at <= utcnow()))


def _public_temporary(row: TemporaryResume) -> dict:
    return {**row.data, "id": row.id, "filename": row.filename, "saved": False}


def get_resume(resume_id: str, user_id: str, db: Session) -> dict:
    prune_temporary_resumes(db)
    db.commit()
    temporary = db.scalar(
        select(TemporaryResume).where(
            TemporaryResume.id == resume_id,
            TemporaryResume.user_id == user_id,
            TemporaryResume.expires_at > utcnow(),
        )
    )
    if temporary:
        return _public_temporary(temporary)
    saved = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id))
    if not saved:
        raise HTTPException(404, "Resume not found. Temporary uploads expire after 24 hours.")
    return {**saved.data, "id": saved.id, "filename": saved.filename, "saved": True}


@router.post("/upload", status_code=201)
async def upload_resume(file: UploadFile = File(...), save: bool = Form(False), user: User = Depends(current_user), db: Session = Depends(get_db)):
    filename = PurePosixPath((file.filename or "resume.pdf").replace("\\", "/")).name[:255]
    if not filename.lower().endswith(".pdf"):
        await file.close()
        raise HTTPException(422, "Only PDF resumes are supported.")
    content = await file.read(MAX_RESUME_BYTES + 1)
    await file.close()
    if len(content) > MAX_RESUME_BYTES:
        raise HTTPException(413, "Please upload a PDF smaller than 5 MB.")
    try:
        parsed = await run_in_threadpool(parse_resume, content)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    resume_id = uid()
    result = {"id": resume_id, "filename": filename, **parsed, "saved": save}
    if save:
        db.add(Resume(id=resume_id, user_id=user.id, filename=filename, data=parsed))
    else:
        prune_temporary_resumes(db)
        db.add(
            TemporaryResume(
                id=resume_id,
                user_id=user.id,
                filename=filename,
                data=parsed,
                expires_at=utcnow() + timedelta(seconds=TEMP_TTL),
            )
        )
    db.commit()
    return result


@router.get("")
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    prune_temporary_resumes(db)
    db.commit()
    saved = [{**row.data, "id": row.id, "filename": row.filename, "saved": True} for row in db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc()))]
    temporary = [_public_temporary(row) for row in db.scalars(select(TemporaryResume).where(TemporaryResume.user_id == user.id, TemporaryResume.expires_at > utcnow()).order_by(TemporaryResume.created_at.desc()))]
    return temporary + saved


@router.delete("/{resume_id}")
def delete_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    temporary = db.scalar(select(TemporaryResume).where(TemporaryResume.id == resume_id, TemporaryResume.user_id == user.id))
    if temporary:
        db.delete(temporary)
        db.commit()
        return {"ok": True}
    saved = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    if not saved:
        raise HTTPException(404, "Resume not found.")
    db.delete(saved)
    db.commit()
    return {"ok": True}

