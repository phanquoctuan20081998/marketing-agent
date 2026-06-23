from moneuxforge.config import settings
from moneuxforge.models import ContentSpec, Metrics
from moneuxforge.ship.publishers.base import NotConfiguredError


class YouTubePublisher:
    def publish(self, spec: ContentSpec) -> str:
        if not (settings.youtube_client_id and settings.youtube_client_secret and settings.youtube_refresh_token):
            raise NotConfiguredError(
                "YouTube Data API (Shorts upload) requires an OAuth client + refresh token for the channel; "
                "set YOUTUBE_CLIENT_ID/YOUTUBE_CLIENT_SECRET/YOUTUBE_REFRESH_TOKEN. "
                "See https://developers.google.com/youtube/v3/guides/uploading_a_video"
            )
        raise NotImplementedError("YouTube publishing is not implemented in this skeleton")

    def fetch_metrics(self, post_id: str) -> Metrics:
        if not settings.youtube_refresh_token:
            raise NotConfiguredError("YOUTUBE_REFRESH_TOKEN is not set")
        raise NotImplementedError("YouTube metrics fetch is not implemented in this skeleton")
