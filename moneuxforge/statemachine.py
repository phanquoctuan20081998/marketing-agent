from sqlmodel import Session

from moneuxforge.models import ContentSpec, ContentSpecStatus, utcnow

# This is the only module allowed to assign ContentSpec.status — every other
# layer calls transition() so an invalid status change raises instead of
# silently corrupting the pipeline state.
TRANSITIONS: dict[ContentSpecStatus, set[ContentSpecStatus]] = {
    ContentSpecStatus.planned: {ContentSpecStatus.drafted},
    ContentSpecStatus.drafted: {ContentSpecStatus.qa_pending, ContentSpecStatus.rejected},
    ContentSpecStatus.qa_pending: {ContentSpecStatus.approved, ContentSpecStatus.rejected},
    ContentSpecStatus.rejected: {ContentSpecStatus.drafted},
    ContentSpecStatus.approved: {ContentSpecStatus.rendered, ContentSpecStatus.repair},
    ContentSpecStatus.rendered: {ContentSpecStatus.scheduled, ContentSpecStatus.repair},
    ContentSpecStatus.repair: {ContentSpecStatus.rendered},
    ContentSpecStatus.scheduled: {ContentSpecStatus.posted},
    ContentSpecStatus.posted: {ContentSpecStatus.analyzed},
    ContentSpecStatus.analyzed: set(),
}


class InvalidTransitionError(Exception):
    pass


def transition(spec: ContentSpec, to: ContentSpecStatus, session: Session | None = None) -> ContentSpec:
    allowed = TRANSITIONS.get(spec.status, set())
    if to not in allowed:
        raise InvalidTransitionError(f"{spec.status} -> {to} not allowed")
    spec.status = to
    spec.updated_at = utcnow()
    if session is not None:
        session.add(spec)
        session.commit()
        session.refresh(spec)
    return spec
