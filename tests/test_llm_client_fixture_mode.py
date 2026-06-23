from moneuxforge.config import settings
from moneuxforge.llm.client import FixtureTransport, get_transport, parse_json_model, set_transport
from moneuxforge.llm.schemas import AngleMinerOutput, ArtDirectorOutput, ContentSpecLLMOutput, QAResult


def test_offline_mode_uses_fixture_transport(monkeypatch):
    set_transport(None)
    monkeypatch.setattr(settings, "openrouter_api_key", None)
    assert isinstance(get_transport(), FixtureTransport)


def test_angle_miner_fixture_matches_schema():
    resp = FixtureTransport().complete("angle_miner", [])
    output = AngleMinerOutput.model_validate_json(resp.content)
    styles = {a.style for a in output.angles}
    assert styles == {"direct_pain", "indirect_narrative", "listicle"}


def test_copywriter_fixture_variants_match_schema():
    for variant in ("image_card", "image_carousel", "video_short", "video_ai_short", "video_stock"):
        resp = FixtureTransport().complete("copywriter", [], fixture_variant=variant)
        ContentSpecLLMOutput.model_validate_json(resp.content)


def test_copywriter_video_short_fixture_has_scene_descriptions():
    resp = FixtureTransport().complete("copywriter", [], fixture_variant="video_short")
    output = ContentSpecLLMOutput.model_validate_json(resp.content)
    assert all(beat.scene_description for beat in output.script.beats)


def test_copywriter_ai_short_fixture_stays_under_10s():
    resp = FixtureTransport().complete("copywriter", [], fixture_variant="video_ai_short")
    output = ContentSpecLLMOutput.model_validate_json(resp.content)
    assert output.script.duration_sec <= 10


def test_copywriter_carousel_fixture_has_scene_descriptions():
    resp = FixtureTransport().complete("copywriter", [], fixture_variant="image_carousel")
    output = ContentSpecLLMOutput.model_validate_json(resp.content)
    assert all(slide["scene_description"] for slide in output.image_plan.template_data["slides"])


def test_image_art_director_fixture_matches_schema():
    resp = FixtureTransport().complete("image_art_director", [])
    ArtDirectorOutput.model_validate_json(resp.content)


def test_parse_json_model_accepts_markdown_fenced_json():
    content = """```json
{
  "gen_prompt": "raw phone-flash photo",
  "negative": "no logos",
  "aspect_ratio": "4:5",
  "model_hint": "nano-banana-pro"
}
```"""
    output = parse_json_model(ArtDirectorOutput, content)
    assert output.gen_prompt == "raw phone-flash photo"


def test_localize_qa_fixture_matches_schema():
    resp = FixtureTransport().complete("localize_qa", [])
    QAResult.model_validate_json(resp.content)
