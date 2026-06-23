from moneuxforge.config import settings
from moneuxforge.models import ContentSpec, Metrics
from moneuxforge.ship.publishers.base import NotConfiguredError


class TikTokPublisher:
    def publish(self, spec: ContentSpec) -> str:
        if not (settings.tiktok_client_key and settings.tiktok_client_secret and settings.tiktok_access_token):
            raise NotConfiguredError(
                "TikTok Content Posting API requires a registered developer app + OAuth user token; "
                "set TIKTOK_CLIENT_KEY/TIKTOK_CLIENT_SECRET/TIKTOK_ACCESS_TOKEN. "
                "See https://developers.tiktok.com/doc/content-posting-api-get-started/"
            )
        raise NotImplementedError("TikTok publishing is not implemented in this skeleton")

    def fetch_metrics(self, post_id: str) -> Metrics:
        if not settings.tiktok_access_token:
            raise NotConfiguredError("TIKTOK_ACCESS_TOKEN is not set")
        raise NotImplementedError("TikTok metrics fetch is not implemented in this skeleton")
