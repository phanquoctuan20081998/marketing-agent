from datetime import datetime, timezone
from enum import Enum
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel
from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

Region = Literal["VN", "JP", "US", "EU"]
Language = Literal["vi", "ja", "en"]
Format = Literal["video_short", "video_ai_short", "video_stock", "image_card", "image_carousel", "image_quote"]


class ContentSpecStatus(str, Enum):
    planned = "planned"
    drafted = "drafted"
    qa_pending = "qa_pending"
    approved = "approved"
    rendered = "rendered"
    repair = "repair"
    scheduled = "scheduled"
    posted = "posted"
    analyzed = "analyzed"
    rejected = "rejected"


class ComplianceFlags(BaseModel):
    exposes_real_money: bool = False
    promises_returns: bool = False
    flags: list[str] = []


class ScriptBeat(BaseModel):
    t: float
    vo: str
    on_screen: str
    scene_description: str = ""


class VideoScript(BaseModel):
    hook_3s: str
    beats: list[ScriptBeat]
    broll_keywords: list[str] = []
    duration_sec: float


class ImagePlan(BaseModel):
    render_mode: Literal["template", "generative", "template_illustrated"]
    template_id: Literal["score_card", "runway_card", "carousel_5", "quote"] | None = None
    template_data: dict | None = None
    gen_prompt: str | None = None
    aspect_ratio: str = "4:5"


class Asset(BaseModel):
    kind: Literal["image", "video"]
    url: str
    lang: str


class Metrics(BaseModel):
    views: int = 0
    saves: int = 0
    shares: int = 0
    installs_attributed: int = 0


def utcnow() -> datetime:
    # Stored naive (UTC) — SQLite drops tzinfo on round-trip, so every
    # comparison against "now" in this codebase uses naive UTC consistently.
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _default_compliance() -> dict:
    return ComplianceFlags().model_dump()


def _default_metrics() -> dict:
    return Metrics().model_dump()


class ContentSpec(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid4()), primary_key=True)
    campaign_id: str = Field(index=True)
    region: str = Field(index=True)
    language: str
    format: str
    angle_id: str

    hook: str
    core_message: str
    cta: str
    post_description: str = ""

    compliance: dict = Field(default_factory=_default_compliance, sa_column=Column(JSON))
    script: dict | None = Field(default=None, sa_column=Column(JSON))
    image_plan: dict | None = Field(default=None, sa_column=Column(JSON))
    assets: list = Field(default_factory=list, sa_column=Column(JSON))

    status: ContentSpecStatus = Field(default=ContentSpecStatus.planned, index=True)
    metrics: dict = Field(default_factory=_default_metrics, sa_column=Column(JSON))

    post_id: str | None = None
    platform: str | None = None
    scheduled_for: datetime | None = None

    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
