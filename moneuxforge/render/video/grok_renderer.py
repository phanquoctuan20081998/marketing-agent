import base64
import subprocess
from pathlib import Path

import httpx

from moneuxforge.llm.client import llm, parse_json_dict
from moneuxforge.models import Asset, ContentSpec, VideoScript
from moneuxforge.storage.local_fs import asset_path

BRAND_LOGO_PATH = Path(__file__).resolve().parents[3] / "brand/03-transparent-m/moneux-m-transparent-white-120.png"


def _prompt(spec: ContentSpec, script: VideoScript) -> str:
    beats = "\n".join(
        f"- {beat.t:.1f}s: visual={beat.scene_description} ; vo={beat.vo} ; in_frame_text={beat.on_screen}"
        for beat in sorted(script.beats, key=lambda b: b.t)
    )
    return (
        "Generate a complete vertical social video for a personal-finance app campaign.\n"
        "Hard constraints: duration under 10 seconds, 9:16, no readable money amounts, no real brand logos, "
        f"no investment-return promise. Generate the short in-frame text directly inside each video frame in the "
        f"target language ({spec.language}); do not rely on later caption overlays. Keep text large, clean, correctly "
        "spelled, very concise, and limited to the provided in_frame_text for that beat. Prefer one short line; "
        "never use more than two lines. Do not generate the Moneux logo; logo insertion happens separately in post.\n"
        "Visual direction: make it feel like a raw motivational street post, not a polished fintech ad. "
        "Use gritty found-photo realism, phone-flash snapshots, night street scenes, grain, high contrast, imperfect framing, "
        "and text physically embedded into the scene: handwritten on a cardboard sign, printed on a shirt, written on a mirror, "
        "shown on a phone held toward camera, pasted on a wall, or tattoo-like on skin. Each beat should look like a striking "
        "social grid post someone would save: simple, bold, emotionally direct, and a little rough around the edges. "
        "Avoid dashboards, generic app mockups, corporate illustrations, glossy finance ads, fake brand logos, profanity, "
        "and direct imitation of any specific creator or existing post.\n"
        f"Hook: {script.hook_3s}\n"
        f"Core message: {spec.core_message}\n"
        f"CTA mood: {spec.cta}\n"
        f"Beat plan:\n{beats}\n"
        "Return either a video file or JSON with video_url/video_base64."
    )


def _write_video_payload(payload: dict, output_path: str) -> bool:
    video_b64 = payload.get("video_base64")
    video_url = payload.get("video_url")

    if video_b64:
        Path(output_path).write_bytes(base64.b64decode(video_b64))
        return True

    if video_url:
        with httpx.stream("GET", video_url, timeout=120) as response:
            response.raise_for_status()
            with Path(output_path).open("wb") as f:
                for chunk in response.iter_bytes():
                    f.write(chunk)
        return True

    if payload.get("fixture_placeholder"):
        Path(output_path).write_bytes(b"offline grok video placeholder\n")
        return False

    raise RuntimeError("grok_video stage returned no video_url or video_base64")


def _insert_logo(in_path: str, out_path: str) -> None:
    if not BRAND_LOGO_PATH.exists():
        Path(out_path).write_bytes(Path(in_path).read_bytes())
        return

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            in_path,
            "-i",
            str(BRAND_LOGO_PATH),
            "-filter_complex",
            "overlay=W-w-36:H-h-36",
            "-c:a",
            "copy",
            out_path,
        ],
        check=True,
        capture_output=True,
    )


def render(spec: ContentSpec) -> list[Asset]:
    script = VideoScript.model_validate(spec.script)
    if script.duration_sec > 10:
        raise ValueError("video_ai_short requires script.duration_sec <= 10")

    raw_path = asset_path(spec.id, "grok_video_raw.mp4")
    output_path = asset_path(spec.id, "grok_video.mp4")
    prompt_path = asset_path(spec.id, "grok_video_prompt.txt")
    prompt = _prompt(spec, script)
    Path(prompt_path).write_text(prompt)

    resp = llm(
        "grok_video",
        messages=[{"role": "user", "content": prompt}],
        video_config={"aspect_ratio": "9:16", "duration_seconds": script.duration_sec},
    )
    has_real_video = _write_video_payload(parse_json_dict(resp.content), raw_path)
    if has_real_video:
        _insert_logo(raw_path, output_path)
    else:
        Path(output_path).write_bytes(Path(raw_path).read_bytes())
    return [Asset(kind="video", url=output_path, lang=spec.language)]
