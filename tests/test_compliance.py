import pytest

from moneuxforge.compliance import check
from moneuxforge.models import ContentSpec, ContentSpecStatus


def _spec(**overrides) -> ContentSpec:
    base = dict(
        campaign_id="c",
        region="VN",
        language="vi",
        format="image_card",
        angle_id="a",
        hook="Bạn không nghèo vì lương thấp",
        core_message="Hiểu rõ tiền của bạn đang đi đâu mỗi tháng.",
        cta="Tìm Moneux trên App Store",
        compliance={"exposes_real_money": False, "promises_returns": False, "flags": []},
        status=ContentSpecStatus.drafted,
    )
    base.update(overrides)
    return ContentSpec(**base)


def test_clean_spec_has_no_violations():
    assert check(_spec()) == []


@pytest.mark.parametrize(
    "hook",
    [
        "Bạn sẽ có 5.000.000 VND trong 1 tháng",
        "Earn $500 today with Moneux",
        "あなたは¥10000を稼げます",
        "Tiết kiệm 2 triệu mỗi tháng",
    ],
)
def test_money_amount_detected(hook):
    violations = check(_spec(hook=hook))
    assert "real_money_amount_detected" in violations


@pytest.mark.parametrize(
    "text",
    [
        "Làm giàu nhanh với Moneux",
        "Guaranteed return 20% mỗi năm",
        "AI invests for you automatically",
    ],
)
def test_banned_phrase_detected(text):
    violations = check(_spec(core_message=text))
    assert any(v.startswith("banned_phrase:") for v in violations)


def test_hook_too_long():
    long_hook = " ".join(["từ"] * 13)
    violations = check(_spec(hook=long_hook))
    assert "hook_too_long" in violations


def test_generative_with_numeric_template_data_is_a_violation():
    spec = _spec(
        image_plan={
            "render_mode": "generative",
            "template_id": None,
            "template_data": {"score": 72},
            "gen_prompt": "abstract finance background",
            "aspect_ratio": "4:5",
        }
    )
    assert "numeric_data_in_generative_image" in check(spec)


def test_money_amount_detected_inside_carousel_slides():
    spec = _spec(
        format="image_carousel",
        image_plan={
            "render_mode": "template_illustrated",
            "template_id": "carousel_5",
            "template_data": {
                "slides": [
                    {"title": "Surprise bill", "body": "A $400 surprise feels like a crisis"},
                ]
            },
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
    )
    assert "real_money_amount_detected" in check(spec)


def test_self_flagged_compliance_is_a_violation():
    spec = _spec(compliance={"exposes_real_money": True, "promises_returns": False, "flags": []})
    assert "compliance_self_flagged_real_money" in check(spec)
