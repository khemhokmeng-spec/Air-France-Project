"""Isolated PostgreSQL test databases; never modify the configured database."""
import os
import unittest
from contextlib import contextmanager
from uuid import uuid4
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url


@contextmanager
def temporary_database(migrate=True):
    configured = os.getenv("TEST_DATABASE_URL")
    if not configured:
        raise unittest.SkipTest("Set TEST_DATABASE_URL to run PostgreSQL integration tests")
    base = make_url(configured)
    if base.get_backend_name() != "postgresql":
        raise ValueError("TEST_DATABASE_URL must use PostgreSQL")
    name = "funding_test_" + uuid4().hex
    admin = create_engine(base, isolation_level="AUTOCOMMIT")
    created = False
    try:
        with admin.connect() as connection:
            connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
        created = True
        url = base.set(database=name).render_as_string(hide_password=False)
        if migrate:
            with patch.dict(os.environ, {"DATABASE_URL": url}):
                command.upgrade(Config("alembic.ini"), "head")
        yield url
    finally:
        if created:
            with admin.connect() as connection:
                connection.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
        admin.dispose()
