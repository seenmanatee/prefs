"""Who is calling? Verify Supabase access tokens and expose the caller.

Supabase Auth signs access tokens with an ES256 private key and publishes the
public keys at {supabase_url}/auth/v1/.well-known/jwks.json. We accept a token
only if ALL of these hold:

- it is signed by one of those keys, with ES256 (so `alg: none` and the
  HS256-with-public-key trick are rejected before any crypto runs);
- `iss` is our Supabase, `aud` is "authenticated", `exp` is in the future;
- `role` is "authenticated" and the user is not anonymous;
- `sub` is a UUID (the user's id).

Any failure gives the same 401, so callers learn nothing about why.
"""

from dataclasses import dataclass
from typing import Annotated, Any
from uuid import UUID

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from prefs.core.config import Settings
from prefs.core.errors import ServiceUnavailableError, UnauthorizedError

_ALGORITHMS = ["ES256"]
_REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub"]
_JWKS_CACHE_SECONDS = 300
_JWKS_TIMEOUT_SECONDS = 5


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str | None


class InvalidTokenError(Exception):
    """The token is not acceptable. The reason is deliberately not exposed."""


class AuthUnavailableError(Exception):
    """The public keys could not be fetched, so no token can be checked."""


class TokenVerifier:
    def __init__(self, *, issuer: str, audience: str, jwks_client: jwt.PyJWKClient) -> None:
        self.issuer = issuer
        self.audience = audience
        self.jwks_client = jwks_client

    @property
    def jwks_url(self) -> str:
        return self.jwks_client.uri

    @classmethod
    def from_settings(cls, settings: Settings) -> TokenVerifier:
        issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1"
        client = jwt.PyJWKClient(
            f"{issuer}/.well-known/jwks.json",
            cache_keys=True,
            lifespan=_JWKS_CACHE_SECONDS,
            timeout=_JWKS_TIMEOUT_SECONDS,
        )
        return cls(issuer=issuer, audience="authenticated", jwks_client=client)

    def verify(self, token: str) -> CurrentUser:
        try:
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)
        except jwt.PyJWKClientConnectionError as exc:
            raise AuthUnavailableError from exc
        except (jwt.PyJWKClientError, jwt.InvalidTokenError) as exc:
            raise InvalidTokenError from exc

        try:
            claims: dict[str, Any] = jwt.decode(
                token,
                key=signing_key,
                algorithms=_ALGORITHMS,
                audience=self.audience,
                issuer=self.issuer,
                options={"require": _REQUIRED_CLAIMS},
            )
        except jwt.InvalidTokenError as exc:
            raise InvalidTokenError from exc

        if claims.get("role") != "authenticated" or claims.get("is_anonymous") is True:
            raise InvalidTokenError
        try:
            user_id = UUID(str(claims["sub"]))
        except ValueError as exc:
            raise InvalidTokenError from exc

        email = claims.get("email")
        return CurrentUser(id=user_id, email=email if isinstance(email, str) else None)


_bearer = HTTPBearer(
    auto_error=False,
    description="Supabase access token. The web app sends it server-side; browsers never hold it.",
)


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> CurrentUser:
    """FastAPI dependency for every protected route.

    A plain `def` on purpose: FastAPI runs it in a worker thread, so the
    (cached, occasional) blocking JWKS fetch never stalls the event loop.
    """
    if credentials is None:
        raise UnauthorizedError(challenge="Bearer")
    verifier: TokenVerifier = request.app.state.token_verifier
    try:
        return verifier.verify(credentials.credentials)
    except InvalidTokenError:
        raise UnauthorizedError(challenge='Bearer error="invalid_token"') from None
    except AuthUnavailableError:
        raise ServiceUnavailableError("Authentication is temporarily unavailable.") from None


AuthenticatedUser = Annotated[CurrentUser, Depends(get_current_user)]
