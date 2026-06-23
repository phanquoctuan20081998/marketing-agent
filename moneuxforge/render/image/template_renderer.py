import base64
import tempfile
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright

from moneuxforge.models import Asset, ContentSpec
from moneuxforge.render.image import art_director, generative_renderer
from moneuxforge.storage.local_fs import asset_path

TEMPLATES_DIR = Path(__file__).parent / "templates"
BRAND_LOGO_PATH = (
    Path(__file__).resolve().parents[3] / "brand" / "03-transparent-m" / "moneux-m-transparent-white-180.png"
)

ASPECT_RATIO_PX = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "16:9": (1920, 1080),
}

_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))


def _inline_css() -> str:
    return (TEMPLATES_DIR / "static" / "style.css").read_text()


def _brand_logo_data_uri() -> str | None:
    if not BRAND_LOGO_PATH.exists():
        return None
    data = BRAND_LOGO_PATH.read_bytes()
    return f"data:image/png;base64,{base64.b64encode(data).decode()}"


def _illustration_data_uri(scene_description: str, aspect_ratio: str) -> str | None:
    if not scene_description:
        return None
    directed = art_director.direct(scene_description, aspect_ratio)
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
        tmp_path = f.name
    try:
        generative_renderer.generate_illustration(directed.gen_prompt, aspect_ratio, tmp_path)
        data = Path(tmp_path).read_bytes()
        return f"data:image/png;base64,{base64.b64encode(data).decode()}"
    finally:
        Path(tmp_path).unlink(missing_ok=True)


def _screenshot(html: str, width: int, height: int, output_path: str) -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.set_content(html, wait_until="load")
        page.screenshot(path=output_path)
        browser.close()


def render(spec: ContentSpec) -> list[Asset]:
    image_plan = spec.image_plan
    template_id = image_plan["template_id"]
    template_data = image_plan.get("template_data") or {}
    aspect_ratio = image_plan.get("aspect_ratio", "4:5")
    illustrated = image_plan.get("render_mode") == "template_illustrated"
    width, height = ASPECT_RATIO_PX.get(aspect_ratio, ASPECT_RATIO_PX["4:5"])
    inline_css = _inline_css()
    logo_data_uri = _brand_logo_data_uri()

    template = _env.get_template(f"{template_id}.html")
    assets: list[Asset] = []

    if template_id == "carousel_5":
        slides = template_data.get("slides", [])
        total = len(slides)
        for i, slide in enumerate(slides, start=1):
            bg_image_data_uri = (
                _illustration_data_uri(slide.get("scene_description", ""), aspect_ratio) if illustrated else None
            )
            html = template.render(
                inline_css=inline_css,
                logo_data_uri=logo_data_uri,
                index=i,
                total=total,
                bg_image_data_uri=bg_image_data_uri,
                **slide,
            )
            output_path = asset_path(spec.id, f"carousel_5_{i}.png")
            _screenshot(html, width, height, output_path)
            assets.append(Asset(kind="image", url=output_path, lang=spec.language))
    else:
        bg_image_data_uri = (
            _illustration_data_uri(template_data.get("scene_description", ""), aspect_ratio) if illustrated else None
        )
        html = template.render(
            inline_css=inline_css, logo_data_uri=logo_data_uri, bg_image_data_uri=bg_image_data_uri, **template_data
        )
        output_path = asset_path(spec.id, f"{template_id}.png")
        _screenshot(html, width, height, output_path)
        assets.append(Asset(kind="image", url=output_path, lang=spec.language))

    return assets
