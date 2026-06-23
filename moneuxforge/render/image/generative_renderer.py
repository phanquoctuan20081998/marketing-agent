import base64
import json
from datetime import date
from pathlib import Path

from moneuxforge.config import settings
from moneuxforge.llm.client import llm, parse_json_dict
from moneuxforge.models import Asset, ContentSpec
from moneuxforge.render.image import art_director
from moneuxforge.storage.local_fs import asset_path


class QuotaExceededError(Exception):
    pass


def _quota_path() -> Path:
    return Path(settings.assets_dir).parent / "image_gen_quota.json"


def _today_used() -> int:
    path = _quota_path()
    if not path.exists():
        return 0
    data = json.loads(path.read_text())
    return data.get(str(date.today()), 0)


def _increment_today() -> None:
    path = _quota_path()
    data = json.loads(path.read_text()) if path.exists() else {}
    key = str(date.today())
    data[key] = data.get(key, 0) + 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data))


def generate_illustration(gen_prompt: str, aspect_ratio: str, output_path: str) -> str:
    """Single chokepoint for every paid image-gen call — quota check + LLM call +
    decode + save, reused by the full-generative image path, illustrated templates,
    and per-beat video scenes so the daily counter is always consulted in one place."""
    if settings.daily_image_gen_quota <= 0:
        raise QuotaExceededError(
            "daily_image_gen_quota is 0 — generative image is disabled by default; "
            "set DAILY_IMAGE_GEN_QUOTA to opt in"
        )
    if _today_used() >= settings.daily_image_gen_quota:
        raise QuotaExceededError(f"daily image-gen quota of {settings.daily_image_gen_quota} reached")

    resp = llm(
        "generative_image",
        messages=[{"role": "user", "content": gen_prompt}],
        image_config={"aspect_ratio": aspect_ratio},
    )
    payload = parse_json_dict(resp.content)
    image_b64 = payload.get("image_base64")
    if not image_b64:
        raise RuntimeError("generative image stage returned no image data")

    Path(output_path).write_bytes(base64.b64decode(image_b64))
    _increment_today()
    return output_path


def render(spec: ContentSpec) -> list[Asset]:
    image_plan = spec.image_plan or {}
    gen_prompt = image_plan.get("gen_prompt")
    aspect_ratio = image_plan.get("aspect_ratio", "4:5")
    if not gen_prompt:
        directed = art_director.direct(f"{spec.hook}. {spec.core_message}", aspect_ratio)
        gen_prompt = directed.gen_prompt

    output_path = asset_path(spec.id, "generative.png")
    generate_illustration(gen_prompt, aspect_ratio, output_path)

    return [Asset(kind="image", url=output_path, lang=spec.language)]
