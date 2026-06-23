import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass
class Settings:
    openrouter_api_key: str | None = field(default_factory=lambda: os.getenv("OPENROUTER_API_KEY") or None)
    openrouter_base_url: str = field(default_factory=lambda: os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"))
    content_planner_model: str = field(
        default_factory=lambda: os.getenv("CONTENT_PLANNER_MODEL", "anthropic/claude-opus-4.7")
    )
    content_planner_fallback_model: str = field(
        default_factory=lambda: os.getenv("CONTENT_PLANNER_FALLBACK_MODEL", "anthropic/claude-sonnet-4")
    )
    content_planner_max_price: float = field(default_factory=lambda: float(os.getenv("CONTENT_PLANNER_MAX_PRICE", "30")))
    image_render_model: str = field(
        default_factory=lambda: os.getenv("IMAGE_RENDER_MODEL")
        or os.getenv("GROK_IMAGE_MODEL")
        or "google/gemini-3.1-flash-image"
    )
    image_render_max_price: float = field(
        default_factory=lambda: float(os.getenv("IMAGE_RENDER_MAX_PRICE") or os.getenv("GROK_IMAGE_MAX_PRICE") or "5")
    )
    grok_video_model: str = field(default_factory=lambda: os.getenv("GROK_VIDEO_MODEL", "x-ai/grok-video"))
    grok_video_max_price: float = field(default_factory=lambda: float(os.getenv("GROK_VIDEO_MAX_PRICE", "0.50")))

    azure_speech_key: str | None = field(default_factory=lambda: os.getenv("AZURE_SPEECH_KEY") or None)
    azure_speech_region: str | None = field(default_factory=lambda: os.getenv("AZURE_SPEECH_REGION") or None)

    tiktok_client_key: str | None = field(default_factory=lambda: os.getenv("TIKTOK_CLIENT_KEY") or None)
    tiktok_client_secret: str | None = field(default_factory=lambda: os.getenv("TIKTOK_CLIENT_SECRET") or None)
    tiktok_access_token: str | None = field(default_factory=lambda: os.getenv("TIKTOK_ACCESS_TOKEN") or None)

    youtube_client_id: str | None = field(default_factory=lambda: os.getenv("YOUTUBE_CLIENT_ID") or None)
    youtube_client_secret: str | None = field(default_factory=lambda: os.getenv("YOUTUBE_CLIENT_SECRET") or None)
    youtube_refresh_token: str | None = field(default_factory=lambda: os.getenv("YOUTUBE_REFRESH_TOKEN") or None)

    instagram_access_token: str | None = field(default_factory=lambda: os.getenv("INSTAGRAM_ACCESS_TOKEN") or None)
    instagram_business_account_id: str | None = field(default_factory=lambda: os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID") or None)

    db_path: str = field(default_factory=lambda: os.getenv("DB_PATH", "data/moneuxforge.db"))
    assets_dir: str = field(default_factory=lambda: os.getenv("ASSETS_DIR", "data/assets"))
    max_daily_spend_usd: float = field(default_factory=lambda: float(os.getenv("MAX_DAILY_SPEND_USD", "5.0")))
    daily_image_gen_quota: int = field(default_factory=lambda: int(os.getenv("DAILY_IMAGE_GEN_QUOTA", "0")))

    @property
    def llm_offline_mode(self) -> bool:
        return self.openrouter_api_key is None


settings = Settings()
