import json
from pathlib import Path
from typing import Protocol, TypeVar

from pydantic import BaseModel

from moneuxforge.config import settings
from moneuxforge.llm.routing import ROUTING

FIXTURES_DIR = Path(__file__).parent / "fixtures"
ModelT = TypeVar("ModelT", bound=BaseModel)


def _strip_markdown_json_fence(content: str) -> str:
    stripped = content.strip()
    if not stripped.startswith("```"):
        return stripped

    lines = stripped.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _extract_json_object(content: str) -> str:
    stripped = _strip_markdown_json_fence(content)
    if stripped.startswith(("{", "[")):
        return stripped

    starts = [idx for idx in (stripped.find("{"), stripped.find("[")) if idx != -1]
    if not starts:
        return stripped
    start = min(starts)
    decoder = json.JSONDecoder()
    _, end = decoder.raw_decode(stripped[start:])
    return stripped[start : start + end]


def parse_json_dict(content: str) -> dict:
    return json.loads(_extract_json_object(content))


def parse_json_model(model: type[ModelT], content: str) -> ModelT:
    return model.model_validate_json(_extract_json_object(content))


class LLMResponse:
    def __init__(self, content: str, usage: dict):
        self.content = content
        self.usage = usage


class LLMTransport(Protocol):
    def complete(self, stage: str, messages: list[dict], **kw) -> LLMResponse: ...


class OpenRouterTransport:
    def __init__(self):
        from openai import OpenAI

        self._client = OpenAI(base_url=settings.openrouter_base_url, api_key=settings.openrouter_api_key)

    def complete(self, stage: str, messages: list[dict], **kw) -> LLMResponse:
        kw.pop("fixture_variant", None)
        cfg = ROUTING[stage]
        extra_body: dict = {"max_price": {"prompt": cfg.max_price, "completion": cfg.max_price}}
        if cfg.fallback:
            extra_body["models"] = [cfg.model, *cfg.fallback]
        if cfg.modalities:
            extra_body["modalities"] = cfg.modalities
            if "image_config" in kw:
                extra_body["image_config"] = kw.pop("image_config")
            if "video_config" in kw:
                extra_body["video_config"] = kw.pop("video_config")

        try:
            resp = self._client.chat.completions.create(
                model=cfg.model,
                messages=messages,
                temperature=cfg.temperature,
                response_format=cfg.response_format,
                extra_body=extra_body,
                **kw,
            )
        except Exception as error:
            message = str(error)
            if "No endpoints found that satisfy the max price" in message:
                raise RuntimeError(
                    f"OpenRouter price cap is too low for stage={stage}, model={cfg.model}. "
                    f"Increase the related *_MAX_PRICE value in .env; current cap is {cfg.max_price}."
                ) from error
            if "not a valid model ID" in message:
                raise RuntimeError(
                    f"OpenRouter model ID is invalid for stage={stage}: {cfg.model}. "
                    "Update the related model variable in .env to a model listed by https://openrouter.ai/api/v1/models."
                ) from error
            raise
        choice = resp.choices[0].message
        usage = resp.usage.model_dump() if resp.usage else {}

        if cfg.modalities and "image" in cfg.modalities:
            # OpenRouter image-output models return generated images as data URIs
            # under message.images, not in message.content — repackage into the
            # same {"image_base64": ...} shape FixtureTransport uses so callers
            # never need to branch on which transport produced the response.
            images = getattr(choice, "images", None) or []
            image_b64 = None
            if images:
                url = images[0].get("image_url", {}).get("url", "")
                image_b64 = url.split(",", 1)[-1] if "," in url else url
            return LLMResponse(content=json.dumps({"image_base64": image_b64}), usage=usage)

        if cfg.modalities and "video" in cfg.modalities:
            videos = getattr(choice, "videos", None) or []
            video_url = None
            video_b64 = None
            if videos:
                url = videos[0].get("video_url", {}).get("url", "")
                if url.startswith("data:") and "," in url:
                    video_b64 = url.split(",", 1)[-1]
                else:
                    video_url = url
            if video_url or video_b64:
                return LLMResponse(content=json.dumps({"video_url": video_url, "video_base64": video_b64}), usage=usage)

        return LLMResponse(content=choice.content or "", usage=usage)


class FixtureTransport:
    def complete(self, stage: str, messages: list[dict], **kw) -> LLMResponse:
        variant = kw.get("fixture_variant")
        filename = f"{stage}_{variant}.json" if variant else f"{stage}.json"
        data = json.loads((FIXTURES_DIR / filename).read_text())
        return LLMResponse(content=json.dumps(data), usage={"prompt_tokens": 0, "completion_tokens": 0, "cost": 0.0})


_transport: LLMTransport | None = None


def get_transport() -> LLMTransport:
    global _transport
    if _transport is None:
        _transport = OpenRouterTransport() if settings.openrouter_api_key else FixtureTransport()
    return _transport


def set_transport(transport: LLMTransport) -> None:
    global _transport
    _transport = transport


def llm(stage: str, messages: list[dict], **kw) -> LLMResponse:
    return get_transport().complete(stage, messages, **kw)
