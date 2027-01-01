"""SQL for folders. Every function takes `owner_id` and filters on it.

That filter is the API's layer of ADR 0005; row-level security is the
database's. Deleted folders (deleted_at set) are invisible here.
"""

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import (
    Column,
    ColumnElement,
    DateTime,
    FetchedValue,
    MetaData,
    RowMapping,
    Table,
    Text,
    Uuid,
    func,
    insert,
    select,
    tuple_,
    update,
)
from sqlalchemy.ext.asyncio import AsyncSession

from prefs.core.pagination import Cursor

metadata = MetaData(schema="app")

folders = Table(
    "folders",
    metadata,
    # FetchedValue: the database fills these in (defaults in migration 0001).
    Column("id", Uuid, primary_key=True, server_default=FetchedValue()),
    Column("owner_id", Uuid, nullable=False),
    Column("name", Text, nullable=False),
    Column("visibility", Text, nullable=False, server_default=FetchedValue()),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=FetchedValue()),
    Column("updated_at", DateTime(timezone=True), nullable=False, server_default=FetchedValue()),
    Column("deleted_at", DateTime(timezone=True)),
)

UNIQUE_NAME_INDEX = "folders_owner_name_key"

_PUBLIC_COLUMNS = (
    folders.c.id,
    folders.c.name,
    folders.c.visibility,
    folders.c.created_at,
    folders.c.updated_at,
)

# Rows come back as read-only mappings: {'id': ..., 'name': ..., ...}.
type FolderRow = RowMapping


def _live(owner_id: UUID) -> tuple[ColumnElement[bool], ...]:
    return (folders.c.owner_id == owner_id, folders.c.deleted_at.is_(None))


async def insert_folder(session: AsyncSession, owner_id: UUID, name: str) -> FolderRow:
    stmt = insert(folders).values(owner_id=owner_id, name=name).returning(*_PUBLIC_COLUMNS)
    return (await session.execute(stmt)).mappings().one()


async def list_folders(
    session: AsyncSession, owner_id: UUID, *, limit: int, after: Cursor | None
) -> Sequence[FolderRow]:
    stmt = select(*_PUBLIC_COLUMNS).where(*_live(owner_id))
    if after is not None:
        stmt = stmt.where(
            tuple_(folders.c.created_at, folders.c.id) > tuple_(after.created_at, after.id)
        )
    stmt = stmt.order_by(folders.c.created_at, folders.c.id).limit(limit)
    return (await session.execute(stmt)).mappings().all()


async def get_folder(session: AsyncSession, owner_id: UUID, folder_id: UUID) -> FolderRow | None:
    stmt = select(*_PUBLIC_COLUMNS).where(folders.c.id == folder_id, *_live(owner_id))
    return (await session.execute(stmt)).mappings().one_or_none()


async def rename_folder(
    session: AsyncSession, owner_id: UUID, folder_id: UUID, name: str
) -> FolderRow | None:
    stmt = (
        update(folders)
        .where(folders.c.id == folder_id, *_live(owner_id))
        .values(name=name, updated_at=func.now())
        .returning(*_PUBLIC_COLUMNS)
    )
    return (await session.execute(stmt)).mappings().one_or_none()


async def soft_delete_folder(session: AsyncSession, owner_id: UUID, folder_id: UUID) -> bool:
    stmt = (
        update(folders)
        .where(folders.c.id == folder_id, *_live(owner_id))
        .values(deleted_at=func.now(), updated_at=func.now())
        .returning(folders.c.id)
    )
    return (await session.execute(stmt)).one_or_none() is not None
