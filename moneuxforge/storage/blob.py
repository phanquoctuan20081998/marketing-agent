from typing import Protocol


class BlobStorage(Protocol):
    def upload(self, local_path: str, remote_key: str) -> str: ...


class LocalFsBlobStorage:
    def upload(self, local_path: str, remote_key: str) -> str:
        return local_path
