"""Access-token verification (GET /v1/me is the simplest protected route).

The API trusts nothing from the client except a token whose signature checks
out against Supabase's public keys and whose claims match what we expect.
Every rejection is the same 401, so an attacker learns nothing about why.
"""

import base64
import hashlib
import hmac
import json
import time
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi.testclient import TestClient

from prefs.core.auth import TokenVerifier
from prefs.core.config import Settings
from prefs.main import create_app
from tests.auth_helpers import (
    TEST_AUDIENCE,
    TEST_ISSUER,
    KeyPair,
    UnreachableJwksClient,
    bearer,
    claims,
    sign,
)

PROBLEM = "application/problem+json"


def _assert_401(response_status: int, headers: dict[str, str], body: dict[str, object]) -> None:
    assert response_status == 401
    assert headers["content-type"] == PROBLEM
    assert headers["www-authenticate"].startswith("Bearer")
    assert body["title"] == "Unauthorized"


def test_me_returns_the_token_user(client: TestClient, signing_key: KeyPair) -> None:
    user_id = uuid.uuid4()
    token = sign(claims(user_id, email="ana@example.test"), signing_key)

    response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json() == {"id": str(user_id), "email": "ana@example.test"}


def test_missing_token_is_401_with_bearer_challenge(client: TestClient) -> None:
    response = client.get("/v1/me")

    _assert_401(response.status_code, dict(response.headers), response.json())
    assert response.headers["www-authenticate"] == "Bearer"


def test_non_bearer_scheme_is_401(client: TestClient) -> None:
    response = client.get("/v1/me", headers={"Authorization": "Basic dXNlcjpwYXNz"})

    assert response.status_code == 401


@pytest.mark.parametrize("token", ["not-a-jwt", "a.b.c", ""])
def test_malformed_token_is_401_invalid_token(client: TestClient, token: str) -> None:
    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})

    _assert_401(response.status_code, dict(response.headers), response.json())


def test_invalid_token_challenge_names_the_error(client: TestClient) -> None:
    response = client.get("/v1/me", headers=bearer("not-a-jwt"))

    assert response.headers["www-authenticate"] == 'Bearer error="invalid_token"'


@pytest.mark.parametrize(
    ("case", "overrides"),
    [
        ("expired", {"exp": int(time.time()) - 60}),
        ("wrong issuer", {"iss": "http://evil.test/auth/v1"}),
        ("wrong audience", {"aud": "someone-else"}),
        ("anonymous role", {"role": "anon"}),
        ("anonymous user", {"is_anonymous": True}),
        ("service role", {"role": "service_role"}),
        ("missing exp", {"exp": None}),
        ("missing sub", {"sub": None}),
        ("sub not a uuid", {"sub": "admin"}),
    ],
)
def test_rejects_bad_claims(
    client: TestClient, signing_key: KeyPair, case: str, overrides: dict[str, object]
) -> None:
    payload = claims()
    payload.update(overrides)
    token = sign({k: v for k, v in payload.items() if v is not None}, signing_key)

    response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 401, case


def test_rejects_token_from_unknown_key(client: TestClient) -> None:
    stranger = KeyPair(kid="stranger-key")

    response = client.get("/v1/me", headers=bearer(sign(claims(), stranger)))

    assert response.status_code == 401


def test_rejects_attacker_key_that_reuses_the_real_kid(client: TestClient) -> None:
    attacker = KeyPair()  # same default kid as the real signing key

    response = client.get("/v1/me", headers=bearer(sign(claims(), attacker)))

    assert response.status_code == 401


def test_rejects_alg_none(client: TestClient) -> None:
    token = jwt.encode(claims(), key=None, algorithm="none")

    response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 401


def test_rejects_hs256_signed_with_the_public_key(
    client: TestClient, signing_key: KeyPair
) -> None:
    # Classic algorithm confusion: an HS256 token whose HMAC secret is the
    # server's *public* key. Built by hand because PyJWT refuses to sign it.
    public_pem = signing_key.private_key.public_key().public_bytes(
        Encoding.PEM, PublicFormat.SubjectPublicKeyInfo
    )

    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    header = b64(json.dumps({"alg": "HS256", "typ": "JWT", "kid": signing_key.kid}).encode())
    payload = b64(json.dumps(claims()).encode())
    signature = hmac.new(public_pem, f"{header}.{payload}".encode(), hashlib.sha256).digest()
    token = f"{header}.{payload}.{b64(signature)}"

    response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 401


def test_rejection_does_not_say_why(client: TestClient, signing_key: KeyPair) -> None:
    token = sign(claims(exp=int(time.time()) - 60), signing_key)

    response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 401
    assert "expired" not in response.text.lower()


def test_unreachable_key_server_is_503(settings: Settings) -> None:
    verifier = TokenVerifier(
        issuer=TEST_ISSUER, audience=TEST_AUDIENCE, jwks_client=UnreachableJwksClient()
    )
    app = create_app(settings, token_verifier=verifier)
    token = sign(claims(), KeyPair())

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/v1/me", headers=bearer(token))

    assert response.status_code == 503
    assert response.headers["content-type"] == PROBLEM


def test_default_verifier_uses_supabase_issuer_and_jwks(settings: Settings) -> None:
    verifier = TokenVerifier.from_settings(settings)

    assert verifier.issuer == "http://auth.test/auth/v1"
    assert verifier.audience == "authenticated"
    assert verifier.jwks_url == "http://auth.test/auth/v1/.well-known/jwks.json"


def test_me_is_documented_with_bearer_security(client: TestClient) -> None:
    schema = client.get("/openapi.json").json()

    operation = schema["paths"]["/v1/me"]["get"]
    assert operation["operationId"] == "getMe"
    assert operation["security"] == [{"HTTPBearer": []}]
    assert "401" in operation["responses"]
