from sqlmodel import Session, select

from moneuxforge.models import ContentSpec, ContentSpecStatus, utcnow
from moneuxforge.ship.analytics.collector import collect
from moneuxforge.ship.publishers.base import get_publisher
from moneuxforge.statemachine import transition


def process_scheduled(session: Session) -> None:
    now = utcnow()
    specs = session.exec(select(ContentSpec).where(ContentSpec.status == ContentSpecStatus.scheduled))
    for spec in specs:
        if spec.scheduled_for and spec.scheduled_for > now:
            continue
        platform = spec.platform or "mock"
        publisher = get_publisher(platform)
        spec.post_id = publisher.publish(spec)
        spec.platform = platform
        transition(spec, ContentSpecStatus.posted, session=session)


def collect_metrics(session: Session) -> None:
    specs = session.exec(select(ContentSpec).where(ContentSpec.status == ContentSpecStatus.posted))
    for spec in specs:
        collect(spec, session)
