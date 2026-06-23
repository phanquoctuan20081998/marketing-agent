import subprocess
import tempfile
from pathlib import Path

from moneuxforge.models import VideoScript


def _srt_timestamp(seconds: float) -> str:
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def _build_srt(script: VideoScript) -> str:
    beats = sorted(script.beats, key=lambda b: b.t)
    lines = []
    for i, beat in enumerate(beats, start=1):
        start = beat.t
        end = beats[i].t if i < len(beats) else script.duration_sec
        lines.append(str(i))
        lines.append(f"{_srt_timestamp(start)} --> {_srt_timestamp(end)}")
        lines.append(beat.on_screen)
        lines.append("")
    return "\n".join(lines)


def burn(in_path: str, script: dict, out_path: str) -> None:
    video_script = VideoScript.model_validate(script)
    srt_content = _build_srt(video_script)

    with tempfile.NamedTemporaryFile("w", suffix=".srt", delete=False) as f:
        f.write(srt_content)
        srt_path = f.name

    try:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                in_path,
                "-vf",
                f"subtitles={srt_path}:force_style='FontName=Arial,FontSize=18,PrimaryColour=&Hffffff&'",
                out_path,
            ],
            check=True,
            capture_output=True,
        )
    finally:
        Path(srt_path).unlink(missing_ok=True)
