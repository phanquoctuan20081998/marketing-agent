import json
from pathlib import Path

from sqlmodel import Session, select

from moneuxforge.config import settings
from moneuxforge.llm.client import llm, parse_json_model
from moneuxforge.llm.schemas import AnalystResult
from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.statemachine import transition

MIN_SAMPLE_SIZE = 20

SYSTEM_PROMPT = """Nhận metrics các asset đã đăng. Tìm điểm chung của nhóm THẮNG (top quartile theo saves+installs_attributed) vs nhóm THUA.
Trả JSON: {"winning_patterns":["..."],"kill":["angle_id cần bỏ"],"boost":["angle_id nhân bản"],"new_angle_seeds":["..."]}
Dựa trên dữ liệu, không bịa. Nếu mẫu quá nhỏ (<20 asset) → nói rõ "insufficient_data": true."""


def _winning_patterns_path() -> Path:
    return Path(settings.assets_dir).parent / "winning_patterns.json"


def load_winning_patterns() -> list[str]:
    path = _winning_patterns_path()
    if not path.exists():
        return []
    return json.loads(path.read_text())


def analyze(campaign_id: str, session: Session) -> AnalystResult:
    specs = list(
        session.exec(
            select(ContentSpec).where(
                ContentSpec.campaign_id == campaign_id,
                ContentSpec.status.in_([ContentSpecStatus.posted, ContentSpecStatus.analyzed]),
            )
        )
    )

    if len(specs) < MIN_SAMPLE_SIZE:
        return AnalystResult(insufficient_data=True)

    scored = sorted(specs, key=lambda s: s.metrics.get("saves", 0) + s.metrics.get("installs_attributed", 0))
    quartile = max(1, len(scored) // 4)
    losers = scored[:quartile]
    winners = scored[-quartile:]

    summary = {
        "winners": [{"angle_id": s.angle_id, "hook": s.hook, "metrics": s.metrics} for s in winners],
        "losers": [{"angle_id": s.angle_id, "hook": s.hook, "metrics": s.metrics} for s in losers],
    }
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": json.dumps(summary)},
    ]
    resp = llm("analytics_analyst", messages)
    result = parse_json_model(AnalystResult, resp.content)

    path = _winning_patterns_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result.winning_patterns))

    for spec in specs:
        if spec.status == ContentSpecStatus.posted:
            transition(spec, ContentSpecStatus.analyzed, session=session)

    return result
