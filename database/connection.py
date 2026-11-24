"""Lazy engine creation; importing models never requires a running database."""
import os
from contextlib import contextmanager
from functools import lru_cache

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


def database_url() -> str:
    load_dotenv()
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Set DATABASE_URL in the environment or .env; see .env.example")
    if make_url(url).get_backend_name() != "postgresql":
        raise ValueError("DATABASE_URL must use PostgreSQL")
    return url


@lru_cache(maxsize=1)
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)


@contextmanager
def session_scope():
    """Commit on success, roll back on failure, and always close the session."""
    with Session(get_engine()) as session:
        with session.begin():
            yield session
