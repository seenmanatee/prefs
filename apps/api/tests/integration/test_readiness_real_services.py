"""Readiness against real Postgres and Redis containers.

Run with `make test-integration` (needs Docker). These prove the real check
functions work, which the unit tests cannot: they replace them with fakes.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from testcontainers.community.postgres import PostgresContainer
from testcontainers.community.redis import RedisContainer

from prefs.core.config import Settings
from prefs.core.health import DependencyUnavailableError, check_postgres, check_redis
from prefs.main import create_app

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def postgres_url() -> Iterator[str]:
    with PostgresContainer("postgres:18-alpine", driver=None) as pg:
        yield pg.get_connection_url()


@pytest.fixture(scope="module")
def redis_url() -> Iterator[str]:
    with RedisContainer("redis:8-alpine") as r:
        yield f"redis://{r.get_container_host_ip()}:{r.get_exposed_port(6379)}/0"


@pytest.mark.anyio
async def test_postgres_check_passes_against_real_postgres(postgres_url: str) -> None:
    await check_postgres(postgres_url)


@pytest.mark.anyio
async def test_redis_check_passes_against_real_redis(redis_url: str) -> None:
    await check_redis(redis_url)


@pytest.mark.anyio
async def test_postgres_check_raises_when_unreachable() -> None:
    with pytest.raises(DependencyUnavailableError):
        await check_postgres("postgresql://x:x@127.0.0.1:1/x")


@pytest.mark.anyio
async def test_redis_check_raises_when_unreachable() -> None:
    with pytest.raises(DependencyUnavailableError):
        await check_redis("redis://127.0.0.1:1/0")


def test_ready_endpoint_is_ok_with_real_services(postgres_url: str, redis_url: str) -> None:
    app = create_app(
        Settings(database_url=postgres_url, redis_url=redis_url, supabase_url="http://auth.test")
    )

    with TestClient(app) as client:
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"postgres": "ok", "redis": "ok"}}
