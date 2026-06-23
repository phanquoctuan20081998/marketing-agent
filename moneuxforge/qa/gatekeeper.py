from sqlmodel import Session

from moneuxforge import compliance
from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.qa.localize_qa import review
from moneuxforge.qa.preflight_repair import repair as preflight_repair
from moneuxforge.statemachine import transition


def _add_flags(spec: ContentSpec, flags: list[str]) -> None:
    current = spec.compliance or {}
    spec.compliance = {**current, "flags": [*current.get("flags", []), *flags]}


def run(spec: ContentSpec, session: Session) -> ContentSpec:
    if preflight_repair(spec):
        session.add(spec)
        session.commit()
        session.refresh(spec)

    violations = compliance.check(spec)
    if violations:
        _add_flags(spec, violations)
        transition(spec, ContentSpecStatus.rejected, session=session)
        return spec

    transition(spec, ContentSpecStatus.qa_pending, session=session)

    qa_result = review(spec)
    if not qa_result.pass_:
        notes = [f"qa:{v}" for v in qa_result.violations]
        if qa_result.fix_hint:
            notes.append(f"qa:fix_hint:{qa_result.fix_hint}")
        _add_flags(spec, notes)
        transition(spec, ContentSpecStatus.rejected, session=session)
        return spec

    transition(spec, ContentSpecStatus.approved, session=session)
    return spec
