from celery import Celery

from core.config import settings

# Create Celery app
celery_app = Celery(
    "agentcore",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["apps.worker.tasks.agent_tasks"],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minute timeout
    worker_prefetch_multiplier=1,  # One task at a time for resource-heavy agent tasks
)
