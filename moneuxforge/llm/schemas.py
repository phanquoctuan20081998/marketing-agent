from typing import Literal

from pydantic import BaseModel, Field

from moneuxforge.models import ComplianceFlags, ImagePlan, VideoScript


class Angle(BaseModel):
    id: str
    pain: str
    hook_seed: str
    style: Literal["direct_pain", "indirect_narrative", "listicle"] = "direct_pain"
    format_fit: list[str]
    region_fit: list[str]


class AngleMinerOutput(BaseModel):
    angles: list[Angle]


class ContentSpecLLMOutput(BaseModel):
    region: str
    language: str
    format: str
    angle_id: str
    hook: str
    core_message: str
    cta: str
    post_description: str
    compliance: ComplianceFlags
    script: VideoScript | None = None
    image_plan: ImagePlan | None = None


class ArtDirectorOutput(BaseModel):
    gen_prompt: str
    negative: str
    aspect_ratio: str
    model_hint: str


class QAResult(BaseModel):
    pass_: bool = Field(alias="pass")
    violations: list[str]
    fix_hint: str
    native_score: int

    model_config = {"populate_by_name": True}


class AnalystResult(BaseModel):
    winning_patterns: list[str] = []
    kill: list[str] = []
    boost: list[str] = []
    new_angle_seeds: list[str] = []
    insufficient_data: bool = False


class RepairResult(BaseModel):
    patched_props: dict
    changed: list[str]
    reason: str
