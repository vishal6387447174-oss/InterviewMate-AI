from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.api.auth import current_user
from backend.config import DEFAULT_SETTINGS
from backend.database.database import get_db
from backend.database.models import Settings, User
from backend.database.schemas import SettingsInput

router = APIRouter(prefix="/api/settings", tags=["Settings"])


@router.get("")
def get_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Settings, user.id)
    return {**DEFAULT_SETTINGS, **(row.data if row else {})}


@router.put("")
def update_settings(payload: SettingsInput, user: User = Depends(current_user), db: Session = Depends(get_db)):
    row = db.get(Settings, user.id)
    if not row:
        row = Settings(user_id=user.id, data=payload.model_dump())
        db.add(row)
    else:
        row.data = payload.model_dump()
    db.commit()
    return {**DEFAULT_SETTINGS, **row.data}

