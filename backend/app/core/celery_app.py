from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "ai_document_search",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

# Production-ready Celery configurations for robust processing under high load
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # Max 1 hour run-time
    imports=[
        "app.tasks.document_tasks"
    ],  # Explicitly register document ingestion tasks
)
