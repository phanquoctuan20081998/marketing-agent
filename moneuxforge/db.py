import os
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy.pool import StaticPool
from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from moneuxforge.config import settings
from moneuxforge import models  # noqa: F401  ensures ContentSpec is registered on SQLModel.metadata

_engine = None


def get_engine():
    global _engine
    if _engine is None:
        db_path = settings.db_path
        if db_path == ":memory:":
            _engine = create_engine(
                "sqlite://",
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
            )
        else:
            os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
            _engine = create_engine(f"sqlite:///{db_path}")
    return _engine


def reset_engine() -> None:
    global _engine
    _engine = None


def init_db() -> None:
    engine = get_engine()
    SQLModel.metadata.create_all(engine)
    inspector = inspect(engine)
    if "contentspec" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("contentspec")}
        if "post_description" not in columns:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE contentspec ADD COLUMN post_description VARCHAR DEFAULT ''"))


@contextmanager
def get_session() -> Iterator[Session]:
    with Session(get_engine()) as session:
        yield session
