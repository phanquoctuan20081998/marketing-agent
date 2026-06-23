import random

from sqlmodel import Session

from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.plan import angle_miner, copywriter
from moneuxforge.ship.analytics.analyst import load_winning_patterns
from moneuxforge.statemachine import transition

LANGUAGE_BY_REGION = {"VN": "vi", "JP": "ja", "US": "en", "EU": "en"}

DEFAULT_FORMAT_WEIGHTS = {"image_card": 0.35, "image_carousel": 0.25, "video_short": 0.4}


def _weighted_choice(weights: dict[str, float]) -> str:
    options = list(weights.keys())
    cumulative = list(weights.values())
    return random.choices(options, weights=cumulative, k=1)[0]


def plan_campaign(
    campaign_id: str,
    region_weights: dict[str, float],
    n: int,
    session: Session,
    format_weights: dict[str, float] | None = None,
    winning_patterns: list[str] | None = None,
) -> list[ContentSpec]:
    format_weights = format_weights or DEFAULT_FORMAT_WEIGHTS
    winning_patterns = winning_patterns if winning_patterns is not None else load_winning_patterns()

    angle_cache: dict[str, list] = {}
    angle_cursor: dict[str, int] = {}

    def next_angle(region: str, format_: str):
        if region not in angle_cache:
            angle_cache[region] = angle_miner.mine(region, winning_patterns, n=4)
            angle_cursor[region] = 0
        angles = angle_cache[region]
        matching = [a for a in angles if format_ in a.format_fit] or angles
        idx = angle_cursor[region] % len(matching)
        angle_cursor[region] += 1
        return matching[idx]

    created: list[ContentSpec] = []
    for _ in range(n):
        region = _weighted_choice(region_weights)
        format_ = _weighted_choice(format_weights)
        language = LANGUAGE_BY_REGION[region]

        angle = next_angle(region, format_)
        llm_out = copywriter.write(angle, format_, region, language)

        spec = ContentSpec(
            campaign_id=campaign_id,
            region=llm_out.region,
            language=llm_out.language,
            format=llm_out.format,
            angle_id=llm_out.angle_id,
            hook=llm_out.hook,
            core_message=llm_out.core_message,
            cta=llm_out.cta,
            post_description=llm_out.post_description,
            compliance=llm_out.compliance.model_dump(),
            script=llm_out.script.model_dump() if llm_out.script else None,
            image_plan=llm_out.image_plan.model_dump() if llm_out.image_plan else None,
            status=ContentSpecStatus.planned,
        )
        session.add(spec)
        session.commit()
        session.refresh(spec)

        transition(spec, ContentSpecStatus.drafted, session=session)
        created.append(spec)

    return created
