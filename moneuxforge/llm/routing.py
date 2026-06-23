from dataclasses import dataclass, field

from moneuxforge.config import settings


@dataclass(frozen=True)
class StageConfig:
    model: str
    temperature: float
    max_price: float
    fallback: list[str] = field(default_factory=list)
    response_format: dict | None = None
    modalities: list[str] | None = None


PLANNER_FALLBACK = [settings.content_planner_fallback_model] if settings.content_planner_fallback_model else []

ROUTING: dict[str, StageConfig] = {
    "angle_miner": StageConfig(
        model=settings.content_planner_model,
        temperature=0.9,
        max_price=settings.content_planner_max_price,
        fallback=PLANNER_FALLBACK,
        response_format={"type": "json_object"},
    ),
    "copywriter": StageConfig(
        model=settings.content_planner_model,
        temperature=0.7,
        max_price=settings.content_planner_max_price,
        fallback=PLANNER_FALLBACK,
        response_format={"type": "json_object"},
    ),
    "image_art_director": StageConfig(
        model=settings.content_planner_model,
        temperature=0.6,
        max_price=settings.content_planner_max_price,
        fallback=PLANNER_FALLBACK,
        response_format={"type": "json_object"},
    ),
    "generative_image": StageConfig(
        model=settings.image_render_model,
        temperature=0.6,
        max_price=settings.image_render_max_price,
        fallback=[],
        modalities=["image", "text"],
    ),
    "grok_video": StageConfig(
        model=settings.grok_video_model,
        temperature=0.6,
        max_price=settings.grok_video_max_price,
        fallback=[],
        response_format={"type": "json_object"},
        modalities=["video", "text"],
    ),
    "localize_qa": StageConfig(
        model=settings.content_planner_model,
        temperature=0.0,
        max_price=settings.content_planner_max_price,
        fallback=PLANNER_FALLBACK,
        response_format={"type": "json_object"},
    ),
    "analytics_analyst": StageConfig(
        model=settings.content_planner_model,
        temperature=0.2,
        max_price=settings.content_planner_max_price,
        fallback=PLANNER_FALLBACK,
        response_format={"type": "json_object"},
    ),
    "render_repair": StageConfig(
        model=settings.content_planner_model,
        temperature=0.2,
        max_price=settings.content_planner_max_price,
        fallback=PLANNER_FALLBACK,
        response_format={"type": "json_object"},
    ),
}
