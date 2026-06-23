import os
import subprocess
from typing import Protocol

from moneuxforge.config import settings

AZURE_VOICE_BY_LANG = {
    "vi": "vi-VN-HoaiMyNeural",
    "ja": "ja-JP-NanamiNeural",
    "en": "en-US-JennyNeural",
}


class TTSProvider(Protocol):
    def synthesize(self, text: str, lang: str, out_path: str) -> None: ...


class AzureTTSProvider:
    def synthesize(self, text: str, lang: str, out_path: str) -> None:
        import azure.cognitiveservices.speech as speechsdk

        speech_config = speechsdk.SpeechConfig(subscription=settings.azure_speech_key, region=settings.azure_speech_region)
        speech_config.speech_synthesis_voice_name = AZURE_VOICE_BY_LANG.get(lang, "en-US-JennyNeural")
        audio_config = speechsdk.audio.AudioOutputConfig(filename=out_path)
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
        result = synthesizer.speak_text_async(text).get()
        if result.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
            raise RuntimeError(f"Azure TTS failed: {result.reason}")


class SayTTSProvider:
    """macOS-only demo fallback (uses the built-in `say` command), not for production use."""

    def synthesize(self, text: str, lang: str, out_path: str) -> None:
        aiff_path = out_path + ".aiff"
        subprocess.run(["say", "-o", aiff_path, text], check=True)
        subprocess.run(["ffmpeg", "-y", "-i", aiff_path, out_path], check=True, capture_output=True)
        os.remove(aiff_path)


def get_tts_provider() -> TTSProvider:
    if settings.azure_speech_key:
        return AzureTTSProvider()
    return SayTTSProvider()
