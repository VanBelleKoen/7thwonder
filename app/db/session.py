"""Database session and engine management."""

from __future__ import annotations

from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

from .models import Base


def _build_engine():
    connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
    return create_engine(
        settings.database_url,
        connect_args=connect_args,
        future=True,
        echo=False,
    )


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


def init_database() -> None:
    """Create database tables in development before migrations exist."""

    Base.metadata.create_all(bind=engine)


def drop_database() -> None:
    """Drop all database tables (development helper)."""

    Base.metadata.drop_all(bind=engine)


def reset_database() -> None:
    """Recreate the schema from scratch (development helper)."""

    drop_database()
    init_database()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    """Provide a transactional scope around a series of operations."""

    session: Session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session() -> Generator[Session, None, None]:
    """FastAPI dependency-compatible session generator."""

    with session_scope() as session:
        yield session
