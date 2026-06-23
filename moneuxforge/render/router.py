from sqlmodel import Session

from moneuxforge.models import Asset, ContentSpec, ContentSpecStatus
from moneuxforge.render.image import generative_renderer, template_renderer
from moneuxforge.render.video import assembler as video_assembler
from moneuxforge.render.video import grok_renderer
from moneuxforge.render.video import repair as video_repair
from moneuxforge.render.video.assembler import RenderFailedError
from moneuxforge.statemachine import transition
from moneuxforge.storage.local_fs import assets_exist


def _dispatch(spec: ContentSpec) -> list[Asset]:
    if spec.format.startswith("image"):
        if (spec.image_plan or {}).get("render_mode") == "generative":
            return generative_renderer.render(spec)
        return template_renderer.render(spec)
    if spec.format == "video_ai_short":
        return grok_renderer.render(spec)
    if spec.format == "video_stock":
        return video_assembler.render(spec, use_ai_scenes=False)
    return video_assembler.render(spec)


def render(spec: ContentSpec, session: Session) -> ContentSpec:
    if spec.status not in (ContentSpecStatus.approved, ContentSpecStatus.repair):
        raise ValueError(f"cannot render spec in status {spec.status}")

    if assets_exist(spec.assets):
        return spec

    try:
        assets = _dispatch(spec)
    except RenderFailedError as error:
        if spec.status != ContentSpecStatus.repair:
            transition(spec, ContentSpecStatus.repair, session=session)
        patched_props = video_repair.repair(error)
        assets = video_assembler.render(spec, prop_overrides=patched_props, use_ai_scenes=spec.format != "video_stock")

    spec.assets = [a.model_dump() for a in assets]
    transition(spec, ContentSpecStatus.rendered, session=session)
    return spec
