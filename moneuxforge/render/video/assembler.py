import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from moneuxforge.models import Asset, ContentSpec, ScriptBeat, VideoScript
from moneuxforge.render.image import art_director, generative_renderer
from moneuxforge.render.video import caption_burner
from moneuxforge.render.video.tts import get_tts_provider
from moneuxforge.storage.local_fs import asset_path

REMOTION_APP_DIR = Path(__file__).parent / "remotion_app"
REMOTION_PUBLIC_DIR = REMOTION_APP_DIR / "public"
BEAT_IMAGE_ASPECT_RATIO = "9:16"


class RenderFailedError(Exception):
    def __init__(self, stderr: str, props: dict):
        super().__init__(stderr)
        self.stderr = stderr
        self.props = props


def _combined_narration(script: VideoScript) -> str:
    return " ".join(beat.vo for beat in sorted(script.beats, key=lambda b: b.t) if beat.vo)


def _beat_image_filenames(spec_id: str, beats: list[ScriptBeat], use_ai_scenes: bool = True) -> list[str]:
    filenames = []
    for i, beat in enumerate(beats):
        if not use_ai_scenes or not beat.scene_description:
            filenames.append("")
            continue
        directed = art_director.direct(beat.scene_description, BEAT_IMAGE_ASPECT_RATIO)
        filename = f"scene_{spec_id}_{i}.png"
        generative_renderer.generate_illustration(
            directed.gen_prompt, BEAT_IMAGE_ASPECT_RATIO, str(REMOTION_PUBLIC_DIR / filename)
        )
        filenames.append(filename)
    return filenames


def render(spec: ContentSpec, prop_overrides: dict | None = None, use_ai_scenes: bool = True) -> list[Asset]:
    script = VideoScript.model_validate(spec.script)

    REMOTION_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)
    audio_filename = f"audio_{spec.id}.wav"
    audio_dest = REMOTION_PUBLIC_DIR / audio_filename

    beat_images = _beat_image_filenames(spec.id, script.beats, use_ai_scenes=use_ai_scenes)
    beats_dicts = [beat.model_dump() for beat in script.beats]
    for beat_dict, image_filename in zip(beats_dicts, beat_images):
        beat_dict["image"] = image_filename

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_wav = Path(tmp_dir) / "narration.wav"
        get_tts_provider().synthesize(_combined_narration(script), spec.language, str(tmp_wav))
        shutil.copyfile(tmp_wav, audio_dest)

        props = {
            "hook_3s": script.hook_3s,
            "beats": beats_dicts,
            "broll_keywords": script.broll_keywords,
            "duration_sec": script.duration_sec,
            "audio_path": audio_filename,
        }
        if prop_overrides:
            props.update(prop_overrides)
        props_path = Path(tmp_dir) / "props.json"
        props_path.write_text(json.dumps(props))

        # absolute paths: the subprocess below runs with cwd=REMOTION_APP_DIR,
        # so a relative output path would resolve against the wrong directory
        raw_mp4 = os.path.abspath(asset_path(spec.id, "video_raw.mp4"))
        result = subprocess.run(
            ["npx", "remotion", "render", "src/index.ts", "FaceShort", raw_mp4, f"--props={props_path}"],
            cwd=str(REMOTION_APP_DIR),
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise RenderFailedError(stderr=result.stderr, props=props)

    final_mp4 = os.path.abspath(asset_path(spec.id, "video_final.mp4"))
    caption_burner.burn(raw_mp4, spec.script, final_mp4)

    return [Asset(kind="video", url=final_mp4, lang=spec.language)]
