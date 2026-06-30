import os

# Guarantee testing environment before importing app settings to prevent side-effects
os.environ["ENVIRONMENT"] = "testing"
os.environ["OPENAI_API_KEY"] = "mock-openai-key-for-testing-only"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.database import Base, get_db
from app.main import app

# Use local test.db file to ensure connection persistence across session instances
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def mock_session_local_globally() -> None:
    """Mock database SessionLocal globally inside Celery tasks to prevent connecting to production DB."""
    from app.tasks import document_tasks

    document_tasks.SessionLocal = TestingSessionLocal


@pytest.fixture(scope="function")
def db_session() -> Session:
    """Fixture that initializes tables, provides a clean session, and tear-downs tables."""
    # Ensure any residual test.db tables are clean
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

        # Dispose of engine to release open file handles to SQLite test.db
        engine.dispose()

        # Clean up the test database file if it exists
        try:
            if os.path.exists("./test.db"):
                os.remove("./test.db")
        except Exception:
            pass


@pytest.fixture(scope="function")
def client(db_session: Session) -> TestClient:
    """Fixture returning a test client with overridden database dependency routing."""

    def _get_test_db() -> Session:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
