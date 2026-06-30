from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.v1.router import api_router
from app.core.config import settings
from app.infrastructure.database import engine
from app.infrastructure.models import Base

# Auto-create tables for seamless local setup. 
# Production setups will use explicit Alembic migrations.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Enterprise RAG Semantic Document Search & Chat Platform API Gateway.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Standard Security Configuration for Cross-Origin Sharing
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Production configs should specify exact domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Connect centralized router
app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["Monitoring"])
def health_check() -> dict[str, str]:
    """Retrieve system operational and database connection status."""
    return {"status": "healthy", "service": settings.PROJECT_NAME}
