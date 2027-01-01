"""Folder rules: what a user may do with their folders.

No HTTP here. Errors are domain errors that the app turns into problem
details. Another user's folder and a missing folder are the same error.
"""

from uuid import UUID

from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from prefs.catalog import repository as repo
from prefs.catalog.schemas import Folder, FolderCreate, FolderPage, FolderUpdate
from prefs.core.errors import BadRequestError, ConflictError, NotFoundError
from prefs.core.pagination import Cursor, InvalidCursorError

_NOT_FOUND = "Folder not found."
_DUPLICATE = "You already have a folder with that name."


def _is_duplicate_name(exc: IntegrityError) -> bool:
    cause = exc.orig
    return (
        isinstance(cause, UniqueViolation) and cause.diag.constraint_name == repo.UNIQUE_NAME_INDEX
    )


class FolderService:
    def __init__(self, session: AsyncSession, owner_id: UUID) -> None:
        self._session = session
        self._owner_id = owner_id

    async def create(self, data: FolderCreate) -> Folder:
        try:
            row = await repo.insert_folder(self._session, self._owner_id, data.name)
        except IntegrityError as exc:
            if _is_duplicate_name(exc):
                raise ConflictError(_DUPLICATE) from None
            raise
        return Folder.model_validate(dict(row))

    async def list(self, *, limit: int, cursor: str | None) -> FolderPage:
        try:
            after = Cursor.decode(cursor) if cursor else None
        except InvalidCursorError:
            raise BadRequestError("Invalid cursor.") from None

        # Fetch one extra row to learn whether another page exists.
        rows = await repo.list_folders(self._session, self._owner_id, limit=limit + 1, after=after)
        page = [Folder.model_validate(dict(r)) for r in rows[:limit]]
        next_cursor = (
            Cursor(created_at=page[-1].created_at, id=page[-1].id).encode()
            if len(rows) > limit
            else None
        )
        return FolderPage(data=page, next_cursor=next_cursor)

    async def get(self, folder_id: UUID) -> Folder:
        row = await repo.get_folder(self._session, self._owner_id, folder_id)
        if row is None:
            raise NotFoundError(_NOT_FOUND)
        return Folder.model_validate(dict(row))

    async def rename(self, folder_id: UUID, data: FolderUpdate) -> Folder:
        try:
            row = await repo.rename_folder(self._session, self._owner_id, folder_id, data.name)
        except IntegrityError as exc:
            if _is_duplicate_name(exc):
                raise ConflictError(_DUPLICATE) from None
            raise
        if row is None:
            raise NotFoundError(_NOT_FOUND)
        return Folder.model_validate(dict(row))

    async def delete(self, folder_id: UUID) -> None:
        if not await repo.soft_delete_folder(self._session, self._owner_id, folder_id):
            raise NotFoundError(_NOT_FOUND)
