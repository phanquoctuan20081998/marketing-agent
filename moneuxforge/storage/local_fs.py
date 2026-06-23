import os

from moneuxforge.config import settings


def asset_path(spec_id: str, filename: str) -> str:
    directory = os.path.join(settings.assets_dir, spec_id)
    os.makedirs(directory, exist_ok=True)
    return os.path.join(directory, filename)


def assets_exist(assets: list[dict]) -> bool:
    if not assets:
        return False
    return all(os.path.exists(asset["url"]) for asset in assets)
