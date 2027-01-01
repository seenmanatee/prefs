"""Alembic environment: plain SQL migrations, run as the schema owner.

The URL comes from the Alembic config (tests set it) or DATABASE_URL.
Alembic's own version table lives in the private `app` schema, so nothing is
created in `public`, which Supabase's REST API exposes.
"""

import os

from alembic import context
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

APP_SCHEMA = "app"


def _url() -> str:
    url = context.config.get_main_option("sqlalchemy.url") or os.environ["DATABASE_URL"]
    # Use psycopg 3 (the driver the app uses), not SQLAlchemy's psycopg2 default.
    return url.replace("postgresql://", "postgresql+psycopg://", 1)


def run_migrations_online() -> None:
    engine = create_engine(_url(), poolclass=NullPool)
    with engine.connect() as connection:
        connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {APP_SCHEMA}"))
        connection.commit()
        context.configure(
            connection=connection,
            version_table_schema=APP_SCHEMA,
            transaction_per_migration=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline (SQL-script) migrations are not supported.")
run_migrations_online()
