from collections.abc import Iterator
from functools import lru_cache


from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from app.config import get_settings


@lru_cache
def get_engine() -> Engine:
    url = get_settings().database_url
    if not url:
        raise RuntimeError("DATABASE_URL is not set. Add it to the .env file.")
    return create_engine(
        url,
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,  # replace connections Neon closed while asleep
        pool_use_lifo=True,  # reuse the warmest connection
        pool_recycle=300,
        connect_args={"connect_timeout": 15},
    )


def check_connection() -> str:
    with get_engine().connect() as conn:
        return conn.execute(text("select version()")).scalar_one()


def get_db() -> Iterator[Session]:
    """One database session per request."""
    with Session(get_engine()) as session:
        yield session
