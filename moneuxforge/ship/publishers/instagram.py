from moneuxforge.config import settings
from moneuxforge.models import ContentSpec, Metrics
from moneuxforge.ship.publishers.base import NotConfiguredError


class InstagramPublisher:
    def publish(self, spec: ContentSpec) -> str:
        if not (settings.instagram_access_token and settings.instagram_business_account_id):
            raise NotConfiguredError(
                "Instagram Graph API (Reels/carousel publishing) requires a Business/Creator account + "
                "long-lived access token; set INSTAGRAM_ACCESS_TOKEN/INSTAGRAM_BUSINESS_ACCOUNT_ID. "
                "See https://developers.facebook.com/docs/instagram-api/guides/content-publishing"
            )
        raise NotImplementedError("Instagram publishing is not implemented in this skeleton")

    def fetch_metrics(self, post_id: str) -> Metrics:
        if not settings.instagram_access_token:
            raise NotConfiguredError("INSTAGRAM_ACCESS_TOKEN is not set")
        raise NotImplementedError("Instagram metrics fetch is not implemented in this skeleton")
