import pytest

from moneuxforge import db
from moneuxforge.config import settings
from moneuxforge.llm import client as llm_client
from moneuxforge.llm.client import FixtureTransport
from moneuxforge.models import ContentSpec, ContentSpecStatus


@pytest.fixture(autouse=True)
def force_offline_llm():
    llm_client.set_transport(FixtureTransport())
    yield
    llm_client.set_transport(None)


@pytest.fixture
def session(monkeypatch):
    monkeypatch.setattr(settings, "db_path", ":memory:")
    db.reset_engine()
    db.init_db()
    with db.get_session() as s:
        yield s
    db.reset_engine()


@pytest.fixture
def sample_spec() -> ContentSpec:
    return ContentSpec(
        campaign_id="test-campaign",
        region="VN",
        language="vi",
        format="image_card",
        angle_id="no-money-where-it-goes",
        hook="Bạn không nghèo vì lương thấp",
        core_message="Hiểu rõ tiền của bạn đang đi đâu mỗi tháng.",
        cta="Tìm Moneux trên App Store",
        compliance={"exposes_real_money": False, "promises_returns": False, "flags": []},
        image_plan={
            "render_mode": "template",
            "template_id": "score_card",
            "template_data": {"score": 72, "label": "Điểm sức khỏe tài chính", "caption": "Bạn đang ở mức Khá"},
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
        status=ContentSpecStatus.drafted,
    )
