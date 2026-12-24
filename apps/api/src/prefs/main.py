from fastapi import FastAPI

from prefs.core.config import Settings


def create_app(settings: Settings | None = None) -> FastAPI:
    return FastAPI()
