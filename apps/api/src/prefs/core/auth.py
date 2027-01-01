from dataclasses import dataclass
from uuid import UUID

import jwt

from prefs.core.config import Settings


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str | None


class TokenVerifier:
    def __init__(self, *, issuer: str, audience: str, jwks_client: jwt.PyJWKClient) -> None:
        self.issuer = issuer
        self.audience = audience
        self.jwks_client = jwks_client

    @property
    def jwks_url(self) -> str:
        raise NotImplementedError

    @classmethod
    def from_settings(cls, settings: Settings) -> TokenVerifier:
        raise NotImplementedError

    def verify(self, token: str) -> CurrentUser:
        raise NotImplementedError
