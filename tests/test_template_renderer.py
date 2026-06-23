import os

from moneuxforge.config import settings
from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.render.image import generative_renderer, template_renderer


def test_render_score_card_produces_real_png(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "assets_dir", str(tmp_path))
    spec = ContentSpec(
        id="test-spec-score-card",
        campaign_id="c",
        region="VN",
        language="vi",
        format="image_card",
        angle_id="a",
        hook="h",
        core_message="m",
        cta="c",
        image_plan={
            "render_mode": "template",
            "template_id": "score_card",
            "template_data": {
                "score": 72,
                "label": "Điểm sức khỏe tài chính",
                "caption": "Bạn đang ở mức Khá",
            },
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
        status=ContentSpecStatus.approved,
    )

    assets = template_renderer.render(spec)

    assert len(assets) == 1
    assert os.path.exists(assets[0].url)
    assert os.path.getsize(assets[0].url) > 1000


def test_render_carousel_produces_five_pngs(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "assets_dir", str(tmp_path))
    spec = ContentSpec(
        id="test-spec-carousel",
        campaign_id="c",
        region="VN",
        language="vi",
        format="image_carousel",
        angle_id="a",
        hook="h",
        core_message="m",
        cta="c",
        image_plan={
            "render_mode": "template",
            "template_id": "carousel_5",
            "template_data": {
                "slides": [{"title": f"Title {i}", "body": f"Body {i}"} for i in range(1, 6)]
            },
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
        status=ContentSpecStatus.approved,
    )

    assets = template_renderer.render(spec)

    assert len(assets) == 5
    for asset in assets:
        assert os.path.exists(asset.url)
        assert os.path.getsize(asset.url) > 1000


def test_render_illustrated_carousel_mixes_ai_and_flat_slides(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "assets_dir", str(tmp_path))
    monkeypatch.setattr(settings, "daily_image_gen_quota", 10)
    monkeypatch.setattr(generative_renderer, "_quota_path", lambda: tmp_path / "quota.json")

    spec = ContentSpec(
        id="test-spec-carousel-illustrated",
        campaign_id="c",
        region="VN",
        language="vi",
        format="image_carousel",
        angle_id="a",
        hook="h",
        core_message="m",
        cta="c",
        image_plan={
            "render_mode": "template_illustrated",
            "template_id": "carousel_5",
            "template_data": {
                "slides": [
                    {"title": "Sai lầm #1", "body": "...", "scene_description": "minh hoạ flat 2D người nhìn điện thoại"},
                    {"title": "Sai lầm #2", "body": "...", "scene_description": ""},
                ]
            },
            "gen_prompt": None,
            "aspect_ratio": "4:5",
        },
        status=ContentSpecStatus.approved,
    )

    assets = template_renderer.render(spec)

    assert len(assets) == 2
    for asset in assets:
        assert os.path.exists(asset.url)
        assert os.path.getsize(asset.url) > 500
