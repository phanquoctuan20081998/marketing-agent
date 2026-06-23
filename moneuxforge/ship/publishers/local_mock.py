import json
import random
from pathlib import Path

from moneuxforge.models import ContentSpec, Metrics
from moneuxforge.storage.local_fs import asset_path


class LocalMockPublisher:
    def publish(self, spec: ContentSpec) -> str:
        post_id = f"mock-{spec.id[:8]}"
        record = {
            "post_id": post_id,
            "spec_id": spec.id,
            "platform": "mock",
            "description": spec.post_description,
            "assets": spec.assets,
        }
        Path(asset_path(spec.id, "publish_record.json")).write_text(json.dumps(record, indent=2))
        return post_id

    def fetch_metrics(self, post_id: str) -> Metrics:
        rng = random.Random(post_id)
        views = rng.randint(500, 5000)
        saves = rng.randint(0, int(views * 0.05))
        shares = rng.randint(0, int(views * 0.02))
        installs = rng.randint(0, int(saves * 0.3))
        return Metrics(views=views, saves=saves, shares=shares, installs_attributed=installs)
