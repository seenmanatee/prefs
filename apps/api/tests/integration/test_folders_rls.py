"""Row-level security: the database's own guarantee, independent of the API.

ADR 0005: even if a repository function forgot `WHERE owner_id = ...`, the
role the API runs as (`prefs_app`) must not be able to see or change another
user's rows. These tests talk SQL directly, bypassing all Python code.
"""

import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
import pytest
from alembic import command
from sqlalchemy import text

from prefs.core.db import create_engine, user_session
from tests.integration.conftest import alembic_config

pytestmark = pytest.mark.integration

ALICE = uuid.UUID("00000000-0000-4000-8000-00000000000a")
BOB = uuid.UUID("00000000-0000-4000-8000-00000000000b")


@contextmanager
def as_app_user(db: str, user_id: uuid.UUID | None) -> Iterator[psycopg.Connection]:
    """A transaction running exactly as the API's request sessions do."""
    with psycopg.connect(db) as conn, conn.transaction():
        conn.execute("SET LOCAL ROLE prefs_app")
        if user_id is not None:
            conn.execute("SELECT set_config('app.user_id', %s, true)", (str(user_id),))
        yield conn


def _insert_folder(admin: psycopg.Connection, owner: uuid.UUID, name: str) -> uuid.UUID:
    row = admin.execute(
        "INSERT INTO app.folders (owner_id, name) VALUES (%s, %s) RETURNING id", (owner, name)
    ).fetchone()
    assert row is not None
    folder_id: uuid.UUID = row[0]
    return folder_id


def test_user_sees_only_their_own_folders(db: str, admin: psycopg.Connection) -> None:
    _insert_folder(admin, ALICE, "Candy")
    _insert_folder(admin, BOB, "Snacks")

    with as_app_user(db, BOB) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM app.folders").fetchall()]

    assert names == ["Snacks"]


def test_no_user_set_sees_nothing(db: str, admin: psycopg.Connection) -> None:
    _insert_folder(admin, ALICE, "Candy")

    with as_app_user(db, None) as conn:
        rows = conn.execute("SELECT * FROM app.folders").fetchall()

    assert rows == []


def test_cannot_insert_a_folder_owned_by_someone_else(db: str) -> None:
    with pytest.raises(psycopg.errors.InsufficientPrivilege), as_app_user(db, BOB) as conn:
        conn.execute("INSERT INTO app.folders (owner_id, name) VALUES (%s, 'Mine now')", (ALICE,))


def test_cannot_update_someone_elses_folder(db: str, admin: psycopg.Connection) -> None:
    folder_id = _insert_folder(admin, ALICE, "Candy")

    with as_app_user(db, BOB) as conn:
        updated = conn.execute(
            "UPDATE app.folders SET name = 'Hacked' WHERE id = %s", (folder_id,)
        ).rowcount

    assert updated == 0
    row = admin.execute("SELECT name FROM app.folders WHERE id = %s", (folder_id,)).fetchone()
    assert row == ("Candy",)


def test_cannot_give_own_folder_to_someone_else(db: str, admin: psycopg.Connection) -> None:
    folder_id = _insert_folder(admin, BOB, "Snacks")

    with pytest.raises(psycopg.errors.InsufficientPrivilege), as_app_user(db, BOB) as conn:
        conn.execute("UPDATE app.folders SET owner_id = %s WHERE id = %s", (ALICE, folder_id))


def test_app_role_cannot_hard_delete(db: str, admin: psycopg.Connection) -> None:
    folder_id = _insert_folder(admin, BOB, "Snacks")

    with pytest.raises(psycopg.errors.InsufficientPrivilege), as_app_user(db, BOB) as conn:
        conn.execute("DELETE FROM app.folders WHERE id = %s", (folder_id,))


def test_app_role_cannot_bypass_rls_or_own_tables(admin: psycopg.Connection) -> None:
    role = admin.execute(
        "SELECT rolbypassrls, rolsuper, rolcanlogin FROM pg_roles WHERE rolname = 'prefs_app'"
    ).fetchone()
    owner = admin.execute(
        "SELECT tableowner FROM pg_tables WHERE schemaname = 'app' AND tablename = 'folders'"
    ).fetchone()
    forced = admin.execute(
        "SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE oid = 'app.folders'::regclass"
    ).fetchone()

    assert role == (False, False, False)
    assert owner is not None
    assert owner[0] != "prefs_app"
    assert forced == (True, True)


def test_nothing_is_created_in_the_public_schema(admin: psycopg.Connection) -> None:
    # Supabase's REST API exposes `public`; our tables (and Alembic's) stay out.
    tables = admin.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
    ).fetchall()

    assert tables == []


def test_folder_names_are_unique_per_owner_ignoring_case(admin: psycopg.Connection) -> None:
    _insert_folder(admin, ALICE, "Candy")
    _insert_folder(admin, BOB, "candy")  # another owner: fine

    with pytest.raises(psycopg.errors.UniqueViolation):
        _insert_folder(admin, ALICE, "CANDY")


def test_a_deleted_folders_name_can_be_reused(admin: psycopg.Connection) -> None:
    folder_id = _insert_folder(admin, ALICE, "Candy")
    admin.execute("UPDATE app.folders SET deleted_at = now() WHERE id = %s", (folder_id,))

    _insert_folder(admin, ALICE, "Candy")


@pytest.mark.parametrize("bad_name", ["", "   ", " padded ", "x" * 61])
def test_database_rejects_invalid_names(admin: psycopg.Connection, bad_name: str) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        _insert_folder(admin, ALICE, bad_name)


@pytest.mark.anyio
async def test_request_sessions_run_as_the_app_role(db: str) -> None:
    engine = create_engine(db)
    try:
        async with user_session(engine, BOB) as session:
            result = await session.execute(
                text("SELECT current_user, current_setting('app.user_id', true)")
            )
            row = result.one()
    finally:
        await engine.dispose()

    assert tuple(row) == ("prefs_app", str(BOB))


def test_migrations_downgrade_and_upgrade_cleanly(database_url: str) -> None:
    config = alembic_config(database_url)

    command.downgrade(config, "base")
    command.upgrade(config, "head")
