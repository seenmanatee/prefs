"""Database access: one engine per app, one transaction per request.

Every user request runs inside `user_session`, which
1. opens a transaction,
2. switches to the `prefs_app` role (`SET LOCAL ROLE`), which is subject to
   row-level security, and
3. records the verified user's id in `app.user_id` for the RLS policies.

Both settings are LOCAL: they end with the transaction, so a pooled
connection never carries one user's identity into another request.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from prefs.core.auth import AuthenticatedUser

APP_ROLE = "prefs_app"


def create_engine(database_url: str) -> AsyncEngine:
    # psycopg 3 for both sync (Alembic) and async (requests).
    url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_async_engine(url, pool_pre_ping=True, pool_size=5, max_overflow=5)


@asynccontextmanager
async def user_session(engine: AsyncEngine, user_id: UUID) -> AsyncIterator[AsyncSession]:
    """A transaction that can only see and change `user_id`'s rows.

    Commits if the block finishes, rolls back if it raises.
    """
    async with AsyncSession(engine, expire_on_commit=False) as session, session.begin():
        await session.execute(text(f"SET LOCAL ROLE {APP_ROLE}"))
        await session.execute(
            text("SELECT set_config('app.user_id', :user_id, true)"), {"user_id": str(user_id)}
        )
        yield session


def get_engine(request: Request) -> AsyncEngine:
    engine: AsyncEngine = request.app.state.engine
    return engine


async def get_user_session(
    user: AuthenticatedUser, engine: Annotated[AsyncEngine, Depends(get_engine)]
) -> AsyncIterator[AsyncSession]:
    async with user_session(engine, user.id) as session:
        yield session


# scope="function": the transaction commits BEFORE the response is sent, so a
# client never sees "201 Created" for something that then fails to commit.
UserSession = Annotated[AsyncSession, Depends(get_user_session, scope="function")]
