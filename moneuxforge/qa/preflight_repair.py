import re

from moneuxforge.models import ContentSpec

ADJACENT_DUPLICATE_WORD_RE = re.compile(r"\b([A-Za-zÀ-ỹ]+)(\s+\1\b)+", re.IGNORECASE)


def _dedupe_adjacent_words(text: str) -> str:
    return ADJACENT_DUPLICATE_WORD_RE.sub(lambda match: match.group(1), text)


def _walk_repair_text(value):
    if isinstance(value, str):
        return _dedupe_adjacent_words(value)
    if isinstance(value, list):
        return [_walk_repair_text(item) for item in value]
    if isinstance(value, dict):
        return {key: _walk_repair_text(item) for key, item in value.items()}
    return value


def _looks_like_cta_slide(slide: dict, cta: str) -> bool:
    text = f"{slide.get('title', '')} {slide.get('body', '')}".lower()
    cta_lower = cta.lower()
    return "moneux" in text or ("app store" in text) or (cta_lower and cta_lower[:24] in text)


def _cta_slide(spec: ContentSpec) -> dict:
    return {
        "title": spec.cta or "Try Moneux",
        "body": spec.post_description or spec.core_message,
        "scene_description": (
            "raw phone-flash street photo of a person holding a plain shirt or cardboard sign toward camera, "
            "short CTA text physically printed or handwritten on it, dark background, gritty grain, no real logos"
        ),
    }


def repair(spec: ContentSpec) -> bool:
    before = (spec.hook, spec.core_message, spec.cta, spec.post_description, spec.script, spec.image_plan)

    spec.hook = _dedupe_adjacent_words(spec.hook)
    spec.core_message = _dedupe_adjacent_words(spec.core_message)
    spec.cta = _dedupe_adjacent_words(spec.cta)
    spec.post_description = _dedupe_adjacent_words(spec.post_description)

    if spec.script:
        spec.script = _walk_repair_text(spec.script)

    if spec.image_plan:
        spec.image_plan = _walk_repair_text(spec.image_plan)
        template_data = spec.image_plan.get("template_data") or {}
        slides = template_data.get("slides")
        if spec.format == "image_carousel" and isinstance(slides, list) and slides:
            last_slide = slides[-1] if isinstance(slides[-1], dict) else {}
            if not _looks_like_cta_slide(last_slide, spec.cta):
                slides.append(_cta_slide(spec))
                template_data["slides"] = slides
                spec.image_plan["template_data"] = template_data

    after = (spec.hook, spec.core_message, spec.cta, spec.post_description, spec.script, spec.image_plan)
    return before != after
