"""Folders, the app role and row-level security.

Revision ID: 0001
Revises:
Create Date: 2027-01-01

ADR 0005: the API runs every request as `prefs_app`, a role that
- cannot log in, is not a superuser and cannot bypass row-level security;
- does not own any table (owners bypass RLS unless it is FORCEd);
- can SELECT, INSERT and UPDATE folders but never DELETE (soft delete only).
Each request sets `app.user_id`; policies compare rows against it.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Roles are cluster-wide, so create it only if another database hasn't.
    op.execute("""
        DO $$
        BEGIN
          IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'prefs_app') THEN
            CREATE ROLE prefs_app NOLOGIN NOSUPERUSER NOBYPASSRLS NOINHERIT;
          END IF;
        END
        $$;
    """)
    # Lets the API's login role `SET ROLE prefs_app` (needed on Supabase,
    # where `postgres` is not a superuser).
    op.execute("GRANT prefs_app TO CURRENT_USER")

    op.execute("CREATE SCHEMA IF NOT EXISTS app")
    op.execute("GRANT USAGE ON SCHEMA app TO prefs_app")

    # The acting user for this transaction, or NULL if none was set.
    op.execute("""
        CREATE FUNCTION app.current_user_id() RETURNS uuid
        LANGUAGE sql STABLE
        AS $$ SELECT nullif(current_setting('app.user_id', true), '')::uuid $$
    """)
    op.execute("GRANT EXECUTE ON FUNCTION app.current_user_id() TO prefs_app")

    op.execute("""
        CREATE TABLE app.folders (
          id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
          owner_id    uuid        NOT NULL,
          name        text        NOT NULL
                      CHECK (char_length(name) BETWEEN 1 AND 60 AND name = btrim(name)),
          visibility  text        NOT NULL DEFAULT 'private'
                      CHECK (visibility IN ('private')),  -- 'shared' etc. arrive in Phase 8
          created_at  timestamptz NOT NULL DEFAULT now(),
          updated_at  timestamptz NOT NULL DEFAULT now(),
          deleted_at  timestamptz
        )
    """)
    # Unique per owner ignoring case, among folders that are not deleted.
    op.execute("""
        CREATE UNIQUE INDEX folders_owner_name_key
          ON app.folders (owner_id, lower(name)) WHERE deleted_at IS NULL
    """)
    # Serves the owner's list in cursor order.
    op.execute("""
        CREATE INDEX folders_owner_created_idx
          ON app.folders (owner_id, created_at, id) WHERE deleted_at IS NULL
    """)

    op.execute("ALTER TABLE app.folders ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE app.folders FORCE ROW LEVEL SECURITY")
    op.execute("""
        CREATE POLICY folders_owner ON app.folders
          FOR ALL TO prefs_app
          USING (owner_id = app.current_user_id())
          WITH CHECK (owner_id = app.current_user_id())
    """)
    op.execute("GRANT SELECT, INSERT, UPDATE ON app.folders TO prefs_app")


def downgrade() -> None:
    op.execute("DROP TABLE app.folders")
    op.execute("DROP FUNCTION app.current_user_id()")
    op.execute("REVOKE USAGE ON SCHEMA app FROM prefs_app")
    # The role and schema stay: the role is cluster-wide, and the schema
    # holds Alembic's own version table.
