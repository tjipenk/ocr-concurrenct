import os
from celery import Celery
from app.config import settings

# Initialize Celery with configuration from settings
# Force refresh settings to ensure we get current environment variables
celery_app = Celery(
    "ocr_concurrent",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=['worker.tasks']  # Include the tasks module
)

# Optional configuration
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Debug output
print(f"Celery broker URL: {celery_app.conf.broker_url}")
print(f"Celery result backend: {celery_app.conf.result_backend}")