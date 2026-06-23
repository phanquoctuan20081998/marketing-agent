from moneuxforge.llm.routing import ROUTING

EXPECTED_STAGES = {
    "angle_miner",
    "copywriter",
    "image_art_director",
    "generative_image",
    "grok_video",
    "localize_qa",
    "analytics_analyst",
    "render_repair",
}


def test_expected_stages_present():
    assert EXPECTED_STAGES.issubset(ROUTING.keys())


def test_every_stage_has_required_fields():
    for stage, cfg in ROUTING.items():
        assert cfg.model, f"{stage} missing model"
        assert cfg.temperature is not None, f"{stage} missing temperature"
        assert cfg.max_price is not None and cfg.max_price > 0, f"{stage} missing a positive max_price cost cap"
        assert isinstance(cfg.fallback, list), f"{stage} fallback must be a list"
