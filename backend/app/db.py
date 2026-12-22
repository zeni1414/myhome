from datetime import UTC, datetime, timedelta

from sqlalchemy import create_engine, event, update
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.models import Base, Comment, Post

IP_HASH_DAYS = 30


def make_engine(url: str):
    if url.startswith("sqlite"):
        engine = create_engine(url, connect_args={"check_same_thread": False})
        event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
        return engine
    return create_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=2)


engine = make_engine(get_settings().sqlalchemy_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def init_db() -> None:
    # Postgres(Supabase)의 테이블은 migrations/ 의 SQL로 만든다. SQLite만 여기서 만든다.
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
    purge_ip_hashes()


def purge_ip_hashes() -> None:
    """30일이 지난 IP 해시를 지운다."""
    limit = datetime.now(UTC) - timedelta(days=IP_HASH_DAYS)
    with SessionLocal.begin() as db:
        for model in (Post, Comment):
            db.execute(update(model).where(model.created_at < limit).values(ip_hash=""))


def get_db():
    with SessionLocal() as db:
        yield db


__all__ = ["Session", "engine", "get_db", "init_db"]
