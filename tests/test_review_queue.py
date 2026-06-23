from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.ship import review_queue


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
        image_plan={
            "render_mode": "template",
            "template_id": "score_card",
            "template_data": {"score": 72, "label": "x", "caption": "y"},
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
        status=ContentSpecStatus.drafted,
    )
    base.update(overrides)
    return ContentSpec(**base)


def test_checkpoint1_approves_clean_spec(session):
    spec = _spec()
    session.add(spec)
    session.commit()
    session.refresh(spec)

    result = review_queue.approve_checkpoint_1(spec.id, session)
    assert result.status == ContentSpecStatus.approved


def test_checkpoint1_rejects_violation(session):
    spec = _spec(hook="Đảm bảo lợi nhuận 5.000.000 VND mỗi tháng")
    session.add(spec)
    session.commit()
    session.refresh(spec)

    result = review_queue.approve_checkpoint_1(spec.id, session)
    assert result.status == ContentSpecStatus.rejected
    assert result.compliance["flags"]


def test_checkpoint1_preflight_repairs_carousel_typo_and_missing_cta(session):
    spec = _spec(
        format="image_carousel",
        hook="5 signs you're financially stuck",
        image_plan={
            "render_mode": "template_illustrated",
            "template_id": "carousel_5",
            "template_data": {
                "slides": [
                    {"title": "Intro", "body": "Look closer", "scene_description": "raw phone-flash mirror photo"},
                    {"title": "Sign 1", "body": "You avoid checking", "scene_description": "cardboard sign"},
                    {"title": "A surprise one unexpected bill bill would shake you", "body": "...", "scene_description": "receipt photo"},
                    {"title": "Sign 3", "body": "Small purchases blur together", "scene_description": "tabletop flash photo"},
                    {"title": "Sign 4", "body": "You guess instead of tracking", "scene_description": "phone held to camera"},
                ]
            },
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
    )
    session.add(spec)
    session.commit()
    session.refresh(spec)

    result = review_queue.approve_checkpoint_1(spec.id, session)

    assert result.status == ContentSpecStatus.approved
    slides = result.image_plan["template_data"]["slides"]
    assert slides[2]["title"] == "A surprise one unexpected bill would shake you"
    assert "Moneux" in slides[-1]["title"]


def test_checkpoint2_approve_schedules(session):
    spec = _spec(
        status=ContentSpecStatus.rendered,
        assets=[{"kind": "image", "url": "/tmp/fake.png", "lang": "vi"}],
    )
    session.add(spec)
    session.commit()
    session.refresh(spec)

    result = review_queue.approve_checkpoint_2(spec.id, session)
    assert result.status == ContentSpecStatus.scheduled
    assert result.scheduled_for is not None


def test_checkpoint2_reject_sends_to_repair(session):
    spec = _spec(status=ContentSpecStatus.rendered)
    session.add(spec)
    session.commit()
    session.refresh(spec)

    result = review_queue.reject_checkpoint_2(spec.id, "creative didn't land", session)
    assert result.status == ContentSpecStatus.repair
