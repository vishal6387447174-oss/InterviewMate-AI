import hashlib
import hmac
import secrets
from datetime import timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from backend.config import COOKIE_NAME, COOKIE_SECURE, DEFAULT_SETTINGS, SESSION_DAYS
from backend.database.database import get_db
from backend.database.models import AuthSession, Profile, Settings, User, as_utc, uid, utcnow
from backend.database.schemas import LoginInput, RegisterInput

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, salt, expected = stored.split("$")
        if algorithm != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1, dklen=64)
        return hmac.compare_digest(digest.hex(), expected)
    except (ValueError, TypeError):
        return False


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def public_user(user):
    return {"id": user.id, "name": user.name, "email": "" if user.is_demo else user.email, "is_demo": user.is_demo}


def current_user(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    auth = db.get(AuthSession, token_hash(token)) if token else None
    expires_at = as_utc(auth.expires_at) if auth else None
    if not auth or not expires_at or expires_at <= utcnow():
        raise HTTPException(401, "Please sign in to continue.")
    user = db.get(User, auth.user_id)
    if not user:
        raise HTTPException(401, "Please sign in to continue.")
    return user


def establish_session(user, response, db, request):
    previous = request.cookies.get(COOKIE_NAME)
    if previous:
        existing = db.get(AuthSession, token_hash(previous))
        if existing:
            db.delete(existing)
    token = secrets.token_urlsafe(48)
    db.add(AuthSession(token_hash=token_hash(token), user_id=user.id, expires_at=utcnow() + timedelta(days=SESSION_DAYS)))
    db.commit()
    response.set_cookie(COOKIE_NAME, token, max_age=SESSION_DAYS * 86400, httponly=True, secure=COOKIE_SECURE, samesite="lax", path="/")
    return {"user": public_user(user)}


def create_user(db, name, email, password, demo=False):
    user = User(id=uid(), name=name, email=email, password_hash=hash_password(password), is_demo=demo)
    db.add(user)
    db.flush()
    db.add(Profile(user_id=user.id))
    db.add(Settings(user_id=user.id, data=DEFAULT_SETTINGS.copy()))
    return user


@router.post("/register", status_code=201)
def register(payload: RegisterInput, response: Response, request: Request, db: Session = Depends(get_db)):
    try:
        user = create_user(db, payload.name, payload.email, payload.password)
        return establish_session(user, response, db, request)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An account with this email already exists.")


@router.post("/login")
def login(payload: LoginInput, response: Response, request: Request, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    # Equal-cost work for unknown accounts reduces account-discovery timing differences.
    stored = user.password_hash if user else hash_password("unavailable-account")
    valid = verify_password(payload.password, stored)
    if not user or user.is_demo or not valid:
        raise HTTPException(401, "Email or password is incorrect.")
    return establish_session(user, response, db, request)


@router.post("/demo")
def demo(response: Response, request: Request, db: Session = Depends(get_db)):
    user = create_user(db, "Demo Learner", f"demo-{uid()}@example.invalid", secrets.token_urlsafe(32), demo=True)
    return establish_session(user, response, db, request)


@router.get("/me")
def me(user: User = Depends(current_user)):
    return {"user": public_user(user)}


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    auth = db.get(AuthSession, token_hash(token)) if token else None
    if auth:
        db.delete(auth)
        db.commit()
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="lax")
    return {"ok": True}
