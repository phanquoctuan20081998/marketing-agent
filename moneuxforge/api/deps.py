from typing import Iterator

from sqlmodel import Session

from moneuxforge.db import get_session as _get_session


def get_session() -> Iterator[Session]:
    with _get_session() as session:
        yield session
