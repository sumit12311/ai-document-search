from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

# Engine configuration with pooling for performance under load
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_recycle=3600,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Declarative Base class for SQLAlchemy 2.0 style static-checked models."""

    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI Dependency providing database session lifecycle control."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
