import time
from pathlib import PurePosixPath
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool
from backend.api.auth import current_user
from backend.config import MAX_RESUME_BYTES
from backend.database.database import get_db
from backend.database.models import Resume, User, uid
from backend.resume.resume_parser import parse_resume

router = APIRouter(prefix="/api/resume", tags=["Resumes"])
# Unsaved documents exist only in this process, for at most 24 hours.
TEMP_RESUMES: dict[str, dict] = {}
TEMP_TTL = 86400


def prune_temporary_resumes():
    now = time.time()
    for resume_id in list(TEMP_RESUMES):
        if TEMP_RESUMES[resume_id]["expires"] <= now:
            del TEMP_RESUMES[resume_id]


def get_resume(resume_id: str, user_id: str, db: Session) -> dict:
    prune_temporary_resumes()
    temporary = TEMP_RESUMES.get(resume_id)
    if temporary and temporary["user_id"] == user_id:
        return temporary["data"]
    saved = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user_id))
    if not saved:
        raise HTTPException(404, "Resume not found. Temporary uploads expire after 24 hours or a server restart.")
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
        db.commit()
    else:
        prune_temporary_resumes()
        TEMP_RESUMES[resume_id] = {"user_id": user.id, "data": result, "expires": time.time() + TEMP_TTL}
    return result


@router.get("")
def list_resumes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    prune_temporary_resumes()
    saved = [{**row.data, "id": row.id, "filename": row.filename, "saved": True} for row in db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.created_at.desc()))]
    temporary = [item["data"] for item in TEMP_RESUMES.values() if item["user_id"] == user.id]
    return temporary + saved


@router.delete("/{resume_id}")
def delete_resume(resume_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    temporary = TEMP_RESUMES.get(resume_id)
    if temporary and temporary["user_id"] == user.id:
        del TEMP_RESUMES[resume_id]
        return {"ok": True}
    saved = db.scalar(select(Resume).where(Resume.id == resume_id, Resume.user_id == user.id))
    if not saved:
        raise HTTPException(404, "Resume not found.")
    db.delete(saved)
    db.commit()
    return {"ok": True}

