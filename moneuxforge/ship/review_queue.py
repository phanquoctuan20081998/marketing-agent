from sqlmodel import Session, select

from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.qa.gatekeeper import run as run_qa
from moneuxforge.statemachine import transition


def list_checkpoint_1(session: Session) -> list[ContentSpec]:
    return list(session.exec(select(ContentSpec).where(ContentSpec.status == ContentSpecStatus.drafted)))


def list_checkpoint_2(session: Session) -> list[ContentSpec]:
    return list(session.exec(select(ContentSpec).where(ContentSpec.status == ContentSpecStatus.rendered)))


def _add_flag(spec: ContentSpec, flag: str) -> None:
    current = spec.compliance or {}
    spec.compliance = {**current, "flags": [*current.get("flags", []), flag]}


def approve_checkpoint_1(spec_id: str, session: Session) -> ContentSpec:
    spec = session.get(ContentSpec, spec_id)
    return run_qa(spec, session)


def reject_checkpoint_1(spec_id: str, reason: str, session: Session) -> ContentSpec:
    spec = session.get(ContentSpec, spec_id)
    _add_flag(spec, f"checkpoint1_rejected:{reason}")
    return transition(spec, ContentSpecStatus.rejected, session=session)


def approve_checkpoint_2(spec_id: str, session: Session) -> ContentSpec:
    from moneuxforge.ship.scheduler import enqueue

    spec = session.get(ContentSpec, spec_id)
    transition(spec, ContentSpecStatus.scheduled, session=session)
    return enqueue(spec, session)


def reject_checkpoint_2(spec_id: str, reason: str, session: Session) -> ContentSpec:
    spec = session.get(ContentSpec, spec_id)
    _add_flag(spec, f"checkpoint2_rejected:{reason}")
    return transition(spec, ContentSpecStatus.repair, session=session)
