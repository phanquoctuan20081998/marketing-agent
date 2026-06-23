import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from moneuxforge.config import settings
from moneuxforge.db import get_session, init_db
from moneuxforge.llm.client import FixtureTransport, set_transport
from moneuxforge.models import ContentSpec, ContentSpecStatus
from moneuxforge.plan import angle_miner, copywriter
from moneuxforge.render.image.generative_renderer import QuotaExceededError
from moneuxforge.render.router import render as render_spec
from moneuxforge.render.video.assembler import RenderFailedError
from moneuxforge.ship import review_queue
from moneuxforge.statemachine import transition
from moneuxforge.worker.jobs import collect_metrics, process_scheduled

LANGUAGE_BY_REGION = {"VN": "vi", "JP": "ja", "US": "en", "EU": "en"}
MONEY_TEXT_RE = re.compile(
    r"[\$₫¥€£]\s?\d[\d,\.]*|\d[\d,\.]*\s?(VND|USD|JPY|EUR|GBP|đồng|triệu|tỷ|yen)",
    re.IGNORECASE,
)


def _angle_fits_format(angle, format: str) -> bool:
    format_fit = set(angle.format_fit)
    if format in format_fit:
        return True
    if format in {"video_ai_short", "video_stock"} and "video_short" in format_fit:
        return True
    return False


def _angle_style_score(angle, format: str) -> int:
    preferred = {
        "image_card": "direct_pain",
        "image_quote": "direct_pain",
        "image_carousel": "listicle",
        "video_short": "indirect_narrative",
        "video_ai_short": "indirect_narrative",
        "video_stock": "indirect_narrative",
    }.get(format)
    return 1 if angle.style == preferred else 0


def _ask(prompt: str, default: str = "") -> str:
    suffix = f" [{default}]" if default else ""
    try:
        value = input(f"{prompt}{suffix}: ").strip()
    except EOFError:
        print()
        return default
    return value or default


def _ask_choice(prompt: str, choices: list[str], default: str) -> str:
    normalized = {choice.lower(): choice for choice in choices}
    while True:
        value = _ask(prompt, default).lower()
        if value in normalized:
            return normalized[value]
        print(f"Vui lòng nhập một trong: {', '.join(choices)}")


def _ask_yes_no(prompt: str, default: bool) -> bool:
    default_text = "Y/n" if default else "y/N"
    while True:
        try:
            value = input(f"{prompt} [{default_text}]: ").strip().lower()
        except EOFError:
            print()
            return default
        if not value:
            return default
        if value in {"y", "yes", "co", "có"}:
            return True
        if value in {"n", "no", "khong", "không"}:
            return False
        print("Nhập y hoặc n.")


def _ask_int(prompt: str, default: int, minimum: int, maximum: int) -> int:
    while True:
        raw = _ask(prompt, str(default))
        try:
            value = int(raw)
        except ValueError:
            print("Vui lòng nhập số nguyên.")
            continue
        if minimum <= value <= maximum:
            return value
        print(f"Vui lòng nhập từ {minimum} đến {maximum}.")


def _ask_float(prompt: str, default: float, minimum: float, maximum: float) -> float:
    while True:
        raw = _ask(prompt, str(default))
        try:
            value = float(raw)
        except ValueError:
            print("Vui lòng nhập số.")
            continue
        if minimum <= value <= maximum:
            return value
        print(f"Vui lòng nhập từ {minimum:g} đến {maximum:g}.")


def _configure_interactive_args(args) -> None:
    print("MoneuxForge interactive content runner")
    args.region = _ask_choice("Region", ["VN", "JP", "US", "EU"], args.region)
    content_type = _ask_choice("Bạn muốn chạy hình hay video? (image/video)", ["image", "video"], "image")

    args.image_count = None
    args.video_duration = None
    if content_type == "image":
        args.image_count = _ask_int("Bao nhiêu hình?", 5, 1, 10)
        args.format = "image_card" if args.image_count == 1 else "image_carousel"
    else:
        args.video_duration = _ask_float("Độ dài video bao nhiêu giây?", 9.0, 1.0, 25.0)
        args.format = "video_ai_short" if args.video_duration <= 10 else "video_stock"

    args.creative_brief = _ask("Nhập prompt/brief nếu có", "")
    live_default = bool(settings.openrouter_api_key)
    args.live_llm = _ask_yes_no("Dùng model thật qua OpenRouter?", live_default)
    args.publish = False
    args.require_approval = True


def _normalize_content_to_request(llm_out, image_count: int | None, video_duration: float | None) -> None:
    if image_count and llm_out.image_plan and llm_out.image_plan.template_data:
        slides = llm_out.image_plan.template_data.get("slides")
        if isinstance(slides, list) and len(slides) > image_count:
            llm_out.image_plan.template_data["slides"] = slides[:image_count]

    if video_duration and llm_out.script:
        llm_out.script.duration_sec = video_duration
        llm_out.script.beats = [beat for beat in llm_out.script.beats if beat.t < video_duration]


def _sanitize_text(text: str) -> str:
    text = MONEY_TEXT_RE.sub("one unexpected bill", text)
    replacements = {
        "guaranteed returns": "clearer planning",
        "guaranteed return": "clearer planning",
        "get rich quick": "get more organized",
        "get rich": "get more organized",
    }
    for bad, safe in replacements.items():
        text = re.sub(re.escape(bad), safe, text, flags=re.IGNORECASE)
    return text


def _sanitize_nested(value):
    if isinstance(value, str):
        return _sanitize_text(value)
    if isinstance(value, list):
        return [_sanitize_nested(item) for item in value]
    if isinstance(value, dict):
        return {key: _sanitize_nested(item) for key, item in value.items()}
    return value


def _sanitize_spec_for_compliance(spec: ContentSpec) -> bool:
    before = (spec.hook, spec.core_message, spec.cta, spec.script, spec.image_plan)

    spec.hook = _sanitize_text(spec.hook)
    spec.core_message = _sanitize_text(spec.core_message)
    spec.cta = _sanitize_text(spec.cta)
    if spec.script:
        spec.script = _sanitize_nested(spec.script)
    if spec.image_plan:
        spec.image_plan = _sanitize_nested(spec.image_plan)

    compliance = spec.compliance or {}
    spec.compliance = {
        **compliance,
        "exposes_real_money": False,
        "promises_returns": False,
        "flags": [],
    }
    after = (spec.hook, spec.core_message, spec.cta, spec.script, spec.image_plan)
    return before != after


def _print_content_preview(spec: ContentSpec) -> None:
    print("\n=== CONTENT PREVIEW ===")
    print(f"Format: {spec.format}")
    print(f"Hook: {spec.hook}")
    print(f"Core: {spec.core_message}")
    print(f"CTA: {spec.cta}")
    if spec.post_description:
        print(f"Post description: {spec.post_description}")

    if spec.image_plan:
        template_data = spec.image_plan.get("template_data") or {}
        slides = template_data.get("slides")
        if isinstance(slides, list):
            print("\nSlides:")
            for i, slide in enumerate(slides, start=1):
                print(f"{i}. {slide.get('title', '')} - {slide.get('body', '')}")
        else:
            print(f"\nImage plan: {template_data}")

    if spec.script:
        print(f"\nVideo duration: {spec.script.get('duration_sec')}s")
        print("Beats:")
        for beat in spec.script.get("beats", []):
            print(f"{beat.get('t', 0)}s - {beat.get('on_screen', '')} | VO: {beat.get('vo', '')}")

    print("=======================\n")


def _rerender_existing_spec(spec_id: str, flat_template: bool = False) -> None:
    init_db()
    with get_session() as session:
        spec = session.get(ContentSpec, spec_id)
        if spec is None:
            raise SystemExit(f"Spec not found: {spec_id}")
        if not spec.format.startswith("image"):
            raise SystemExit(f"Spec {spec_id} is format={spec.format}; rerender-spec-id currently supports image specs only.")
        if spec.status not in (ContentSpecStatus.approved, ContentSpecStatus.rendered, ContentSpecStatus.repair):
            raise SystemExit(f"Spec {spec_id} is status={spec.status}; expected approved/rendered/repair.")

        print(f"Rerendering {spec.id} ({spec.format})...")
        original_image_plan = spec.image_plan
        spec.assets = []
        if flat_template and spec.image_plan:
            spec.image_plan = {**spec.image_plan, "render_mode": "template"}
        session.add(spec)
        session.commit()
        session.refresh(spec)

        if spec.status == ContentSpecStatus.rendered:
            transition(spec, ContentSpecStatus.repair, session=session)

        spec = render_spec(spec, session)
        if flat_template and original_image_plan:
            spec.image_plan = original_image_plan
            session.add(spec)
            session.commit()
            session.refresh(spec)
        for asset in spec.assets:
            print(f"      asset produced: {asset['url']}")
        print("\nFinal status: rendered")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run the MoneuxForge pipeline end-to-end. Fully offline by default "
            "(fixture LLM responses, macOS `say` TTS, mock publisher) — no API keys required. "
            "Note: checkpoint ordering runs compliance + Localize-QA on the spec/copy "
            "before render, per the literal state-machine order (see plan notes)."
        )
    )
    parser.add_argument("--region", choices=["VN", "JP", "US", "EU"], default="VN")
    parser.add_argument(
        "--format",
        choices=["image_card", "image_carousel", "image_quote", "video_short", "video_ai_short", "video_stock"],
        default="image_card",
    )
    parser.add_argument("--campaign-id", default="moneux-demo")
    parser.add_argument("--platform", choices=["mock", "tiktok", "youtube", "instagram"], default="mock")
    parser.add_argument("--image-count", type=int, default=None, help="number of image slides/cards to generate")
    parser.add_argument("--video-duration", type=float, default=None, help="target video duration in seconds")
    parser.add_argument("--creative-brief", default="", help="optional user prompt/brief for the content")
    parser.add_argument("--interactive", action="store_true", help="ask for format/count/duration/brief before running")
    parser.add_argument("--require-approval", action="store_true", help="print content and require approval before render")
    parser.add_argument("--rerender-spec-id", default="", help="force rerender an existing image spec by id")
    parser.add_argument(
        "--rerender-flat-template",
        action="store_true",
        help="rerender existing image spec without AI illustration backgrounds",
    )
    parser.add_argument(
        "--publish",
        action="store_true",
        help="continue after rendering and run scheduling/publishing jobs; disabled by default",
    )
    parser.add_argument(
        "--live-llm",
        action="store_true",
        help="use OPENROUTER_API_KEY from .env instead of fixture LLM responses",
    )
    parser.add_argument(
        "--inject-violation",
        action="store_true",
        help="mutate the hook to include a banned phrase + money amount, to demo the compliance rejection path",
    )
    args = parser.parse_args()

    if args.rerender_spec_id:
        _rerender_existing_spec(args.rerender_spec_id, flat_template=args.rerender_flat_template)
        return

    if args.interactive or len(sys.argv) == 1:
        _configure_interactive_args(args)

    if not args.live_llm:
        set_transport(FixtureTransport())

    init_db()
    language = LANGUAGE_BY_REGION[args.region]

    with get_session() as session:
        llm_mode = "live OpenRouter" if args.live_llm else "offline fixtures"
        print(f"[1/6] Mining angle for region={args.region} ({llm_mode})...")
        angles = angle_miner.mine(args.region, winning_patterns=[], n=4, creative_brief=args.creative_brief)
        matching_angles = [candidate for candidate in angles if _angle_fits_format(candidate, args.format)]
        angle = max(matching_angles, key=lambda candidate: _angle_style_score(candidate, args.format)) if matching_angles else angles[0]
        print(f"      angle: {angle.id} — {angle.hook_seed}")

        print(f"[2/6] Writing copy for format={args.format}...")
        llm_out = copywriter.write(
            angle,
            args.format,
            args.region,
            language,
            creative_brief=args.creative_brief,
            image_count=args.image_count,
            video_duration=args.video_duration,
        )
        _normalize_content_to_request(llm_out, args.image_count, args.video_duration)

        spec = ContentSpec(
            campaign_id=args.campaign_id,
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
            platform=args.platform,
        )
        session.add(spec)
        session.commit()
        session.refresh(spec)
        transition(spec, ContentSpecStatus.drafted, session=session)
        print(f'      spec {spec.id} hook: "{spec.hook}"')

        if _sanitize_spec_for_compliance(spec):
            session.add(spec)
            session.commit()
            session.refresh(spec)
            print("      compliance cleanup: removed real money amounts / risky claims before preview")

        if args.require_approval:
            _print_content_preview(spec)
            if not _ask_yes_no("Duyệt content này để chạy tiếp render file?", False):
                print("Đã dừng trước bước render. Không tạo asset.")
                return

        if args.inject_violation:
            spec.hook = spec.hook + " — đảm bảo lợi nhuận 500.000 VND"
            session.add(spec)
            session.commit()
            session.refresh(spec)
            print(f'      [--inject-violation] mutated hook: "{spec.hook}"')

        print("[3/6] Checkpoint #1 (compliance + Localize-QA)...")
        spec = review_queue.approve_checkpoint_1(spec.id, session)
        if spec.status == ContentSpecStatus.rejected:
            print(f"      REJECTED — flags: {spec.compliance.get('flags')}")
            print("      (compliance gate correctly blocked this spec before render)")
            sys.exit(0)
        print(f"      approved -> status={spec.status}")

        print("[4/6] Rendering...")
        try:
            spec = render_spec(spec, session)
        except RenderFailedError as e:
            print(f"      RENDER FAILED after self-repair retry (spec left at status=repair): {e.stderr[-500:]}")
            print("      hint: for video_short, run `npm install` in moneuxforge/render/video/remotion_app first")
            sys.exit(1)
        except QuotaExceededError as e:
            print(f"      RENDER FAILED — {e}")
            print("      hint: set DAILY_IMAGE_GEN_QUOTA in .env to opt in to paid AI illustration")
            sys.exit(1)
        for asset in spec.assets:
            print(f"      asset produced: {asset['url']}")

        if not args.publish:
            print("\nFinal status: rendered")
            print("Publishing skipped. Use --publish to schedule and post.")
            return

        print("[5/6] Checkpoint #2 (final asset approval) + scheduling...")
        spec = review_queue.approve_checkpoint_2(spec.id, session)

        print("[6/6] Running worker jobs (publish + collect metrics) now...")
        process_scheduled(session)
        collect_metrics(session)
        session.refresh(spec)

        print(f"\nFinal status: {spec.status}")
        print(f"Platform: {spec.platform} ; post_id: {spec.post_id}")
        print(f"Metrics: {spec.metrics}")


if __name__ == "__main__":
    main()
