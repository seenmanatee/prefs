"""The OpenAPI document is a contract: the web app's TypeScript client is
generated from it, so operation names and documented responses matter."""

from typing import Any

from fastapi import FastAPI


def _schema(app: FastAPI) -> dict[str, Any]:
    return app.openapi()


def test_health_operations_have_stable_names(app: FastAPI) -> None:
    paths = _schema(app)["paths"]

    assert paths["/health"]["get"]["operationId"] == "getHealth"
    assert paths["/health/ready"]["get"]["operationId"] == "getReadiness"


def test_readiness_documents_its_503_problem_response(app: FastAPI) -> None:
    responses = _schema(app)["paths"]["/health/ready"]["get"]["responses"]

    assert set(responses["503"]["content"]) == {"application/problem+json"}


def test_problem_schema_is_published_in_components(app: FastAPI) -> None:
    schemas = _schema(app)["components"]["schemas"]

    assert {"type", "title", "status", "detail", "instance", "request_id"} <= set(
        schemas["Problem"]["properties"]
    )


def test_schema_has_title_and_version(app: FastAPI) -> None:
    info = _schema(app)["info"]

    assert info["title"] == "prefs API"
    assert info["version"]
