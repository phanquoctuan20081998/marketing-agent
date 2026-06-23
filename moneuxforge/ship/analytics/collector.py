from sqlmodel import Session

from moneuxforge.models import ContentSpec
from moneuxforge.ship.publishers.base import get_publisher


def collect(spec: ContentSpec, session: Session) -> ContentSpec:
    publisher = get_publisher(spec.platform or "mock")
    metrics = publisher.fetch_metrics(spec.post_id)
    spec.metrics = metrics.model_dump()
    session.add(spec)
    session.commit()
    session.refresh(spec)
    return spec
