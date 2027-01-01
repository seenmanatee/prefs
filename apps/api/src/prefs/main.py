"""Application factory.

Run with: uvicorn prefs.main:create_app --factory
A factory (instead of a module-level `app`) means importing this module never
reads the environment, so tests and the OpenAPI export can pass their own
Settings.
"""

from importlib.metadata import version

from fastapi import FastAPI

from prefs.core import health
from prefs.core.auth import TokenVerifier
from prefs.core.config import Settings
from prefs.core.errors import register_error_handlers
from prefs.core.request_id import RequestIdMiddleware


def create_app(
    settings: Settings | None = None, *, token_verifier: TokenVerifier | None = None
) -> FastAPI:
    app = FastAPI(title="prefs API", version=version("prefs-api"))
    app.state.settings = settings or Settings()

    app.add_middleware(RequestIdMiddleware)
    register_error_handlers(app)

    app.include_router(health.router)
    return app
