"""RFC 9457 problem details for every error response.

https://www.rfc-editor.org/rfc/rfc9457
"""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

from prefs.core.request_id import REQUEST_ID_HEADER, get_request_id

PROBLEM_JSON = "application/problem+json"

logger = logging.getLogger(__name__)


class Problem(BaseModel):
    """Problem details body. Extra members (like `checks`) are allowed by the RFC."""

    model_config = ConfigDict(extra="allow")

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    request_id: str | None = None


def problem_response_doc(description: str) -> dict[str, Any]:
    """OpenAPI snippet for a route's problem response.

    Deliberately no `model=`: FastAPI would also list it under
    application/json, which this API never sends for errors. The schema is
    published by `register_error_handlers` instead.
    """
    return {
        "description": description,
        "content": {PROBLEM_JSON: {"schema": {"$ref": "#/components/schemas/Problem"}}},
    }


def _publish_problem_schema(app: FastAPI) -> None:
    generate = app.openapi

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            schema = generate()
            components = schema.setdefault("components", {}).setdefault("schemas", {})
            components["Problem"] = Problem.model_json_schema()
            app.openapi_schema = schema
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]


def problem_response(
    request: Request,
    status: int,
    *,
    detail: str | None = None,
    headers: Mapping[str, str] | None = None,
    **extensions: Any,
) -> JSONResponse:
    title = HTTPStatus(status).phrase
    body: dict[str, Any] = {"type": "about:blank", "title": title, "status": status}
    if detail and detail != title:
        body["detail"] = detail
    body["instance"] = request.url.path
    request_id = get_request_id(request)
    if request_id:
        body["request_id"] = request_id
    body.update(extensions)
    return JSONResponse(body, status_code=status, headers=headers, media_type=PROBLEM_JSON)


class AppError(Exception):
    """Base for errors that services raise and clients should see.

    Services raise these (never HTTPException), so business code has no HTTP
    imports; one handler turns them into problem details.
    """

    status: HTTPStatus = HTTPStatus.INTERNAL_SERVER_ERROR

    def __init__(self, detail: str | None = None, *, headers: Mapping[str, str] | None = None):
        super().__init__(detail or self.status.phrase)
        self.detail = detail
        self.headers = headers


class UnauthorizedError(AppError):
    status = HTTPStatus.UNAUTHORIZED

    def __init__(self, *, challenge: str = "Bearer") -> None:
        super().__init__(
            "Missing or invalid access token.", headers={"WWW-Authenticate": challenge}
        )


class BadRequestError(AppError):
    status = HTTPStatus.BAD_REQUEST


class NotFoundError(AppError):
    """Also used for other users' resources: never confirm they exist."""

    status = HTTPStatus.NOT_FOUND


class ConflictError(AppError):
    status = HTTPStatus.CONFLICT


class ServiceUnavailableError(AppError):
    status = HTTPStatus.SERVICE_UNAVAILABLE


async def _app_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, AppError):
        raise exc
    return problem_response(request, exc.status, detail=exc.detail, headers=exc.headers)


async def _http_exception(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, StarletteHTTPException):  # narrows the type for mypy
        raise exc
    return problem_response(request, exc.status_code, detail=exc.detail, headers=exc.headers)


async def _validation_error(request: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, RequestValidationError):
        raise exc
    # Keep only location, message and type: never echo the submitted input.
    errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return problem_response(request, HTTPStatus.UNPROCESSABLE_CONTENT, errors=errors)


async def _unhandled(request: Request, exc: Exception) -> JSONResponse:
    request_id = get_request_id(request)
    logger.exception("unhandled error", extra={"request_id": request_id})
    # This handler runs in Starlette's outermost middleware, outside
    # RequestIdMiddleware, so the header has to be added here.
    headers = {REQUEST_ID_HEADER: request_id} if request_id else None
    return problem_response(
        request,
        HTTPStatus.INTERNAL_SERVER_ERROR,
        detail="An unexpected error occurred.",
        headers=headers,
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(StarletteHTTPException, _http_exception)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(Exception, _unhandled)
    _publish_problem_schema(app)
