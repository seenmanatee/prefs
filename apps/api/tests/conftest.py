"""Shared fixtures for all API tests."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from prefs.core.auth import TokenVerifier
from prefs.core.config import Settings
from prefs.main import create_app
from tests.auth_helpers import TEST_AUDIENCE, TEST_ISSUER, KeyPair, StaticJwksClient


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def settings() -> Settings:
    # Unit tests never touch real services: these URLs point nowhere on purpose.
    return Settings(
        database_url="postgresql://test:test@127.0.0.1:1/test",
        redis_url="redis://127.0.0.1:1/0",
        supabase_url="http://auth.test",
        ready_timeout_seconds=0.2,
    )


@pytest.fixture
def signing_key() -> KeyPair:
    """The key 'Supabase' signs test tokens with."""
    return KeyPair()


@pytest.fixture
def token_verifier(signing_key: KeyPair) -> TokenVerifier:
    return TokenVerifier(
        issuer=TEST_ISSUER, audience=TEST_AUDIENCE, jwks_client=StaticJwksClient(signing_key)
    )


@pytest.fixture
def app(settings: Settings, token_verifier: TokenVerifier) -> FastAPI:
    return create_app(settings, token_verifier=token_verifier)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    # raise_server_exceptions=False lets us assert on the 500 response a real
    # client would get, instead of the exception bubbling into the test.
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
