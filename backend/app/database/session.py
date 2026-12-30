from collections.abc import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def make_engine(url=None):
    engine = create_engine(url or get_settings().database_url(), pool_pre_ping=True, pool_recycle=3600)

    @event.listens_for(engine, "connect")
    def _set_session(dbapi_conn, _record):
        with dbapi_conn.cursor() as cur:
            cur.execute("SET time_zone = '+00:00'")
            cur.execute("SET SESSION sql_mode = CONCAT(@@sql_mode, ',STRICT_TRANS_TABLES')")

    return engine


_factory: sessionmaker | None = None


def get_db() -> Iterator[Session]:
    global _factory
    if _factory is None:
        _factory = sessionmaker(make_engine(), expire_on_commit=False)
    with _factory() as session:
        yield session
