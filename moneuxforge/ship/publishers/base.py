from typing import Protocol

from moneuxforge.models import ContentSpec, Metrics


class NotConfiguredError(Exception):
    pass


class Publisher(Protocol):
    def publish(self, spec: ContentSpec) -> str: ...

    def fetch_metrics(self, post_id: str) -> Metrics: ...


def get_publisher(platform: str) -> Publisher:
    from moneuxforge.ship.publishers.instagram import InstagramPublisher
    from moneuxforge.ship.publishers.local_mock import LocalMockPublisher
    from moneuxforge.ship.publishers.tiktok import TikTokPublisher
    from moneuxforge.ship.publishers.youtube import YouTubePublisher

    registry = {
        "mock": LocalMockPublisher,
        "tiktok": TikTokPublisher,
        "youtube": YouTubePublisher,
        "instagram": InstagramPublisher,
    }
    if platform not in registry:
        raise ValueError(f"unknown platform: {platform}")
    return registry[platform]()
