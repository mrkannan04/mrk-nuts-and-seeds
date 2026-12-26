"""SQLAlchemy database engine, session factory, declarative base, and serverless-safe lazy init."""
import logging
import threading
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.config import get_settings

logger = logging.getLogger("mrk.db")
settings = get_settings()

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

_init_lock = threading.Lock()
_db_initialized = False


class Base(DeclarativeBase):
    """Base declarative class for all ORM models."""
    pass


def ensure_db_initialized() -> None:
    """Ensure tables exist and initial seed data is loaded (safe for serverless cold starts)."""
    global _db_initialized
    if _db_initialized:
        return
    with _init_lock:
        if _db_initialized:
            return
        from app import models  # noqa: F401 - register all ORM models on Base
        from app.seed import seed_database

        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        try:
            seed_database(db)
        finally:
            db.close()
        _db_initialized = True


def get_db():
    """FastAPI dependency yielding a scoped database session."""
    ensure_db_initialized()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
