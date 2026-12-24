"""Settings, read from environment variables (and .env in development)."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    redis_url: str
    ready_timeout_seconds: float = 2.0
