"""Application factory.

Run with: uvicorn prefs.main:create_app --factory
A factory (instead of a module-level `app`) means importing this module never
reads the environment, so tests and the OpenAPI export can pass their own
Settings and fakes.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI

from prefs import api_v1
from prefs.core import health
from prefs.core.auth import TokenVerifier
from prefs.core.config import Settings
from prefs.core.db import create_engine
from prefs.core.errors import register_error_handlers
from prefs.core.request_id import RequestIdMiddleware


def create_app(
    settings: Settings | None = None, *, token_verifier: TokenVerifier | None = None
) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # The pool connects lazily on first use; close it cleanly on shutdown.
        yield
        await app.state.engine.dispose()

    app = FastAPI(title="prefs API", version=version("prefs-api"), lifespan=lifespan)
    app.state.settings = settings
    app.state.engine = create_engine(settings.database_url)
    app.state.token_verifier = token_verifier or TokenVerifier.from_settings(settings)

    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)

    app.include_router(health.router)
    app.include_router(api_v1.router)
    return app
