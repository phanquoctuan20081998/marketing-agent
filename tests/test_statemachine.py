import subprocess
from pathlib import Path

import pytest

from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.statemachine import InvalidTransitionError, transition


def _spec(status: ContentSpecStatus) -> ContentSpec:
    return ContentSpec(
        campaign_id="c",
        region="VN",
        language="vi",
        format="image_card",
        angle_id="a",
        hook="h",
        core_message="m",
        cta="c",
        status=status,
    )


@pytest.mark.parametrize(
    "from_status,to_status",
    [
        (ContentSpecStatus.planned, ContentSpecStatus.drafted),
        (ContentSpecStatus.drafted, ContentSpecStatus.qa_pending),
        (ContentSpecStatus.drafted, ContentSpecStatus.rejected),
        (ContentSpecStatus.qa_pending, ContentSpecStatus.approved),
        (ContentSpecStatus.qa_pending, ContentSpecStatus.rejected),
        (ContentSpecStatus.rejected, ContentSpecStatus.drafted),
        (ContentSpecStatus.approved, ContentSpecStatus.rendered),
        (ContentSpecStatus.approved, ContentSpecStatus.repair),
        (ContentSpecStatus.rendered, ContentSpecStatus.scheduled),
        (ContentSpecStatus.rendered, ContentSpecStatus.repair),
        (ContentSpecStatus.repair, ContentSpecStatus.rendered),
        (ContentSpecStatus.scheduled, ContentSpecStatus.posted),
        (ContentSpecStatus.posted, ContentSpecStatus.analyzed),
    ],
)
def test_valid_transitions(from_status, to_status):
    spec = _spec(from_status)
    transition(spec, to_status)
    assert spec.status == to_status


@pytest.mark.parametrize(
    "from_status,to_status",
    [
        (ContentSpecStatus.planned, ContentSpecStatus.approved),
        (ContentSpecStatus.drafted, ContentSpecStatus.rendered),
        (ContentSpecStatus.analyzed, ContentSpecStatus.posted),
        (ContentSpecStatus.rendered, ContentSpecStatus.analyzed),
    ],
)
def test_invalid_transitions_raise(from_status, to_status):
    spec = _spec(from_status)
    with pytest.raises(InvalidTransitionError):
        transition(spec, to_status)


def test_no_module_outside_statemachine_assigns_status_directly():
    moneuxforge_dir = Path(__file__).resolve().parent.parent / "moneuxforge"
    result = subprocess.run(
        ["grep", "-rn", "--include=*.py", "-E", r"\.status = ", str(moneuxforge_dir)],
        capture_output=True,
        text=True,
    )
    offending = [line for line in result.stdout.splitlines() if "statemachine.py" not in line]
    assert offending == [], f"found direct .status assignment outside statemachine.py: {offending}"
