from apscheduler.schedulers.asyncio import AsyncIOScheduler

from moneuxforge.db import get_session
from moneuxforge.worker import jobs


def _run_process_scheduled() -> None:
    with get_session() as session:
        jobs.process_scheduled(session)


def _run_collect_metrics() -> None:
    with get_session() as session:
        jobs.collect_metrics(session)


def register_jobs(scheduler: AsyncIOScheduler, interval_minutes: int = 5) -> None:
    scheduler.add_job(_run_process_scheduled, "interval", minutes=interval_minutes, id="process_scheduled")
    scheduler.add_job(_run_collect_metrics, "interval", minutes=interval_minutes, id="collect_metrics")
