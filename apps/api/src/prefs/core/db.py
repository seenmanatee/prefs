from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession


def create_engine(database_url: str) -> AsyncEngine:
    raise NotImplementedError


@asynccontextmanager
async def user_session(engine: AsyncEngine, user_id: UUID) -> AsyncIterator[AsyncSession]:
    raise NotImplementedError
    yield
