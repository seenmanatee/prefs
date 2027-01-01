"""Test-only token factory: a local EC key pair standing in for Supabase Auth.

Tokens are signed exactly like Supabase's (ES256 with a `kid`), and the
verifier reads the matching public key from an in-memory JWKS, so tests
exercise the real PyJWT code path with no network.
"""

import json
import time
import uuid
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import ec
from jwt.algorithms import ECAlgorithm

TEST_ISSUER = "http://auth.test/auth/v1"
TEST_AUDIENCE = "authenticated"
TEST_KID = "test-key-1"


class KeyPair:
    def __init__(self, kid: str = TEST_KID) -> None:
        self.kid = kid
        self.private_key = ec.generate_private_key(ec.SECP256R1())

    def public_jwk(self) -> dict[str, Any]:
        jwk: dict[str, Any] = json.loads(ECAlgorithm.to_jwk(self.private_key.public_key()))
        jwk.update({"kid": self.kid, "alg": "ES256", "use": "sig"})
        return jwk


class StaticJwksClient(jwt.PyJWKClient):
    """PyJWKClient whose key set comes from memory instead of HTTP."""

    def __init__(self, *keys: KeyPair) -> None:
        super().__init__("http://auth.test/auth/v1/.well-known/jwks.json", cache_keys=False)
        self._jwks = {"keys": [k.public_jwk() for k in keys]}

    def fetch_data(self) -> Any:
        return self._jwks


class UnreachableJwksClient(jwt.PyJWKClient):
    def __init__(self) -> None:
        super().__init__("http://auth.test/auth/v1/.well-known/jwks.json", cache_keys=False)

    def fetch_data(self) -> Any:
        raise jwt.PyJWKClientConnectionError("connection refused")


def claims(sub: uuid.UUID | str | None = None, **overrides: Any) -> dict[str, Any]:
    now = int(time.time())
    base: dict[str, Any] = {
        "iss": TEST_ISSUER,
        "aud": TEST_AUDIENCE,
        "sub": str(sub or uuid.uuid4()),
        "role": "authenticated",
        "email": "person@example.test",
        "iat": now,
        "exp": now + 3600,
        "is_anonymous": False,
    }
    base.update(overrides)
    return {k: v for k, v in base.items() if v is not None}


def sign(payload: dict[str, Any], key: KeyPair, *, kid: str | None = None) -> str:
    return jwt.encode(payload, key.private_key, algorithm="ES256", headers={"kid": kid or key.kid})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
