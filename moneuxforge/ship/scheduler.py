from datetime import datetime

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session

from moneuxforge.models import ContentSpec, utcnow

POLL_INTERVAL_MINUTES = 5


def enqueue(spec: ContentSpec, session: Session, scheduled_for: datetime | None = None) -> ContentSpec:
    spec.scheduled_for = scheduled_for or utcnow()
    session.add(spec)
    session.commit()
    session.refresh(spec)
    return spec


def create_scheduler() -> AsyncIOScheduler:
    from moneuxforge.worker.loop import register_jobs

    scheduler = AsyncIOScheduler()
    register_jobs(scheduler, interval_minutes=POLL_INTERVAL_MINUTES)
    return scheduler
