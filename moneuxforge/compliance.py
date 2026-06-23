import re

from moneuxforge.models import ContentSpec

MONEY_RE = re.compile(
    r"[\$₫¥€£]\s?\d|\d[\d,\.]*\s?(VND|USD|JPY|EUR|GBP|đồng|triệu|tỷ|yen)",
    re.IGNORECASE,
)

BANNED_PHRASES = [
    "get rich",
    "get rich quick",
    "guaranteed return",
    "guaranteed returns",
    "risk-free return",
    "ai invests for you",
    "ai will make you money",
    "làm giàu nhanh",
    "làm giàu",
    "lợi nhuận đảm bảo",
    "đảm bảo lợi nhuận",
    "cam kết lợi nhuận",
    "ai tự đầu tư",
    "ai đầu tư hộ",
    "確実なリターン",
    "保証されたリターン",
    "億万長者になれる",
]

NUMERIC_TEMPLATE_KEYS = {"score", "months", "amount", "net_worth", "runway"}


def _all_text(spec: ContentSpec) -> str:
    texts = [spec.hook, spec.core_message, spec.cta, spec.post_description]
    if spec.script:
        texts.append(spec.script.get("hook_3s", ""))
        for beat in spec.script.get("beats", []):
            texts.append(beat.get("vo", ""))
            texts.append(beat.get("on_screen", ""))
    if spec.image_plan:
        template_data = spec.image_plan.get("template_data") or {}
        texts.extend(_walk_text(template_data))
        if spec.image_plan.get("gen_prompt"):
            texts.append(spec.image_plan["gen_prompt"])
    return " ".join(t for t in texts if t)


def _walk_text(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        texts: list[str] = []
        for nested in value.values():
            texts.extend(_walk_text(nested))
        return texts
    if isinstance(value, list):
        texts: list[str] = []
        for nested in value:
            texts.extend(_walk_text(nested))
        return texts
    return [str(value)]


def check(spec: ContentSpec) -> list[str]:
    violations: list[str] = []
    combined = _all_text(spec)
    lowered = combined.lower()

    if len(spec.hook.split()) > 12:
        violations.append("hook_too_long")

    if MONEY_RE.search(combined):
        violations.append("real_money_amount_detected")

    for phrase in BANNED_PHRASES:
        if phrase.lower() in lowered:
            violations.append(f"banned_phrase:{phrase}")

    compliance = spec.compliance or {}
    if compliance.get("exposes_real_money"):
        violations.append("compliance_self_flagged_real_money")
    if compliance.get("promises_returns"):
        violations.append("compliance_self_flagged_promises_returns")

    if spec.image_plan and spec.image_plan.get("render_mode") == "generative":
        template_data = spec.image_plan.get("template_data")
        if template_data and NUMERIC_TEMPLATE_KEYS & template_data.keys():
            violations.append("numeric_data_in_generative_image")

    if "real_money_amount_detected" in violations and not compliance.get("exposes_real_money"):
        spec.compliance = {**compliance, "exposes_real_money": True}

    return violations


def gate(spec: ContentSpec) -> bool:
    return len(check(spec)) == 0
