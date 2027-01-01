"""Settings, read from environment variables.

In development, `make dev` passes the repo's .env file to uvicorn. In
containers, the platform injects real environment variables. Nothing here
reads files directly, so tests and scripts can build Settings explicitly.
"""

from fastapi import Request
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    # Base URL of Supabase (local: http://127.0.0.1:55321). Tokens are
    # verified against {supabase_url}/auth/v1/.well-known/jwks.json.
    supabase_url: str
    # Each readiness check gets this long before it counts as failed.
    ready_timeout_seconds: float = 2.0


def get_settings(request: Request) -> Settings:
    """FastAPI dependency: the Settings the app was created with."""
    settings: Settings = request.app.state.settings
    return settings
