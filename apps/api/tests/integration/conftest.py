"""Fixtures for tests against a real, migrated Postgres (needs Docker).

One container per test session; every test starts with empty app tables.
Postgres 17 matches what the local Supabase stack runs.
"""

from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from testcontainers.community.postgres import PostgresContainer

API_DIR = Path(__file__).resolve().parents[2]


def alembic_config(database_url: str) -> Config:
    config = Config(str(API_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(API_DIR / "migrations"))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    with PostgresContainer("postgres:17-alpine", driver=None) as pg:
        url = pg.get_connection_url()
        command.upgrade(alembic_config(url), "head")
        yield url


@pytest.fixture
def db(database_url: str) -> Iterator[str]:
    """A migrated database with empty app tables. Yields its URL."""
    with psycopg.connect(database_url, autocommit=True) as conn:
        conn.execute("TRUNCATE app.folders")
    yield database_url


@pytest.fixture
def admin(db: str) -> Iterator[psycopg.Connection]:
    """A connection as the table owner (bypasses RLS). For arranging data only."""
    with psycopg.connect(db, autocommit=True) as conn:
        yield conn
