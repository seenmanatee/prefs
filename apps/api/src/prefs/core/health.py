"""Liveness and readiness endpoints.

/health        Is the process up? No dependencies, always cheap.
/health/ready  Can this instance serve traffic? Checks Postgres and Redis
               concurrently, each with a timeout.
"""

import logging
from collections.abc import Awaitable, Callable
from functools import partial
from http import HTTPStatus
from typing import Annotated, Literal

import anyio
import psycopg
import redis.asyncio as aioredis
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from redis.exceptions import RedisError

from prefs.core.config import Settings, get_settings
from prefs.core.errors import problem_response, problem_response_doc

logger = logging.getLogger(__name__)

type ReadinessCheck = Callable[[], Awaitable[None]]
type CheckStatus = Literal["ok", "error"]

_CONNECT_TIMEOUT_SECONDS = 2


class DependencyUnavailableError(Exception):
    """A dependency (database, cache) could not be reached."""


class HealthResponse(BaseModel):
    status: Literal["ok"]


class ReadinessResponse(BaseModel):
    status: Literal["ok"]
    checks: dict[str, CheckStatus]


async def check_postgres(url: str) -> None:
    try:
        async with await psycopg.AsyncConnection.connect(
            url, connect_timeout=_CONNECT_TIMEOUT_SECONDS
        ) as conn:
            await conn.execute("SELECT 1")
    except (psycopg.Error, OSError) as exc:
        raise DependencyUnavailableError("postgres") from exc


async def check_redis(url: str) -> None:
    client = aioredis.from_url(
        url,
        socket_connect_timeout=_CONNECT_TIMEOUT_SECONDS,
        socket_timeout=_CONNECT_TIMEOUT_SECONDS,
    )
    try:
        await client.ping()
    except (RedisError, OSError) as exc:
        raise DependencyUnavailableError("redis") from exc
    finally:
        await client.aclose()


def get_readiness_checks(
    settings: Annotated[Settings, Depends(get_settings)],
) -> dict[str, ReadinessCheck]:
    """Dependency so tests (and future modules) can swap the set of checks."""
    return {
        "postgres": partial(check_postgres, settings.database_url),
        "redis": partial(check_redis, settings.redis_url),
    }


async def _run_check(name: str, check: ReadinessCheck, limit_seconds: float) -> CheckStatus:
    try:
        with anyio.fail_after(limit_seconds):
            await check()
    except Exception:
        # Details go to logs only; the response just says "error".
        logger.warning("readiness check failed", extra={"check": name}, exc_info=True)
        return "error"
    return "ok"


router = APIRouter(tags=["health"])


@router.get("/health", operation_id="getHealth")
async def health() -> HealthResponse:
    return HealthResponse(status="ok")


@router.get(
    "/health/ready",
    operation_id="getReadiness",
    response_model=ReadinessResponse,
    responses={HTTPStatus.SERVICE_UNAVAILABLE: problem_response_doc("A dependency is down")},
)
async def ready(
    request: Request,
    checks: Annotated[dict[str, ReadinessCheck], Depends(get_readiness_checks)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> ReadinessResponse | JSONResponse:
    results: dict[str, CheckStatus] = {}

    async def run(name: str, check: ReadinessCheck) -> None:
        results[name] = await _run_check(name, check, settings.ready_timeout_seconds)

    async with anyio.create_task_group() as tg:
        for name, check in checks.items():
            tg.start_soon(run, name, check)

    ordered = dict(sorted(results.items()))
    if all(status == "ok" for status in ordered.values()):
        return ReadinessResponse(status="ok", checks=ordered)
    return problem_response(
        request,
        HTTPStatus.SERVICE_UNAVAILABLE,
        detail="One or more dependencies are unavailable.",
        checks=ordered,
    )
