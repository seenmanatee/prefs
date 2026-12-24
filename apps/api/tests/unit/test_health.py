"""Liveness (/health) and readiness (/health/ready).

Liveness answers "is the process up?" and never touches dependencies, so a
database outage does not make the orchestrator restart healthy API pods.
Readiness answers "can this instance serve traffic?" and checks Postgres and
Redis, each with a timeout so one hung dependency cannot hang the probe.
"""

import time

import anyio
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prefs.core.health import ReadinessCheck, get_readiness_checks


async def _ok() -> None:
    return None


async def _fail() -> None:
    raise ConnectionError("connection refused")


async def _hang() -> None:
    await anyio.sleep(10)


def _use_checks(app: FastAPI, checks: dict[str, ReadinessCheck]) -> None:
    app.dependency_overrides[get_readiness_checks] = lambda: checks


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_does_not_run_readiness_checks(app: FastAPI, client: TestClient) -> None:
    _use_checks(app, {"postgres": _fail})

    response = client.get("/health")

    assert response.status_code == 200


def test_ready_returns_200_when_all_checks_pass(app: FastAPI, client: TestClient) -> None:
    _use_checks(app, {"postgres": _ok, "redis": _ok})

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"postgres": "ok", "redis": "ok"}}


def test_ready_returns_503_problem_details_when_a_check_fails(
    app: FastAPI, client: TestClient
) -> None:
    _use_checks(app, {"postgres": _ok, "redis": _fail})

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["status"] == 503
    assert body["title"] == "Service Unavailable"
    assert body["checks"] == {"postgres": "ok", "redis": "error"}


def test_ready_does_not_leak_dependency_error_messages(app: FastAPI, client: TestClient) -> None:
    _use_checks(app, {"redis": _fail})

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert "connection refused" not in response.text


def test_ready_treats_a_hung_check_as_failed(app: FastAPI, client: TestClient) -> None:
    # settings fixture sets ready_timeout_seconds=0.2
    _use_checks(app, {"postgres": _hang, "redis": _ok})

    started = time.monotonic()
    response = client.get("/health/ready")
    elapsed = time.monotonic() - started

    assert elapsed < 2  # the probe gives up after the timeout, not after 10 s

    assert response.status_code == 503
    assert response.json()["checks"] == {"postgres": "error", "redis": "ok"}


def test_default_readiness_checks_cover_postgres_and_redis(client: TestClient) -> None:
    # No override: the real checks run against the unreachable test URLs.
    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["checks"] == {"postgres": "error", "redis": "error"}
