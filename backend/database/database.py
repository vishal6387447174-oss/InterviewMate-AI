from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool
from backend.config import DATABASE_URL, IS_VERCEL


class Base(DeclarativeBase):
    pass


def _build_engine_kwargs(url: str) -> dict:
    if url.startswith("sqlite"):
        return {"connect_args": {"check_same_thread": False}, "pool_pre_ping": True}

    kwargs: dict = {"pool_pre_ping": True}
    parsed = make_url(url)
    host = (parsed.host or "").lower()
    if "sslmode" not in parsed.query and host not in {"localhost", "127.0.0.1", "::1"}:
        kwargs["connect_args"] = {"sslmode": "require"}

    if IS_VERCEL:
        kwargs["poolclass"] = NullPool
    else:
        kwargs["pool_recycle"] = 300
        kwargs["pool_size"] = 5
        kwargs["max_overflow"] = 10
    return kwargs


engine = create_engine(DATABASE_URL, **_build_engine_kwargs(DATABASE_URL))
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=5000")

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    with SessionLocal() as session:
        yield session


def check_db_connection() -> dict:
    """Verify live database connectivity without exposing connection details."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ok", "dialect": engine.dialect.name}
    except Exception:
        return {"status": "error", "dialect": engine.dialect.name, "detail": "Database connection failed."}


def init_db():
    from backend.database import models  # noqa: F401
    Base.metadata.create_all(bind=engine)

