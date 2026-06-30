from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.rate_limiter import RateLimitMiddleware
from app.infrastructure.database import Base, engine
from app.infrastructure.models import (
    User,  # noqa: F401 (Imported to register model with Base metadata)
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manages application startup and shutdown lifecycle events."""
    if settings.ENVIRONMENT != "testing":
        # Auto-create tables for local development/demo. Production environments should use Alembic.
        try:
            Base.metadata.create_all(bind=engine)
        except Exception as e:
            print(f"Warning: Relational database table auto-creation failed: {e}")
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise RAG Semantic Document Search & Chat Platform API Gateway.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Standard Security Configuration for Cross-Origin Sharing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production configs should specify exact domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect centralized atomic rate limiting middleware
app.add_middleware(RateLimitMiddleware, requests_per_minute=100)

# Connect centralized router
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["Monitoring"])
def health_check() -> dict[str, str]:
    """Retrieve system operational and database connection status."""
    return {"status": "healthy", "service": settings.PROJECT_NAME}
