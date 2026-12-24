"""All errors use one format: RFC 9457 problem details (application/problem+json).

Clients then need exactly one error-handling path, and nothing internal
(stack traces, exception messages, echoed input) leaks out.
"""

from fastapi import FastAPI
from fastapi.testclient import TestClient

PROBLEM = "application/problem+json"


def test_unknown_route_returns_404_problem_details(client: TestClient) -> None:
    response = client.get("/nope", headers={"X-Request-ID": "req-1"})

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM
    assert response.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
        "instance": "/nope",
        "request_id": "req-1",
    }


def test_wrong_method_returns_405_problem_details(client: TestClient) -> None:
    response = client.post("/health")

    assert response.status_code == 405
    assert response.headers["content-type"] == PROBLEM
    assert response.json()["title"] == "Method Not Allowed"


def test_validation_error_returns_422_with_field_errors(app: FastAPI, client: TestClient) -> None:
    @app.get("/_test/items/{item_id}")
    def _item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    response = client.get("/_test/items/not-a-number")

    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM
    body = response.json()
    assert body["title"] == "Unprocessable Content"
    assert body["status"] == 422
    assert len(body["errors"]) == 1
    error = body["errors"][0]
    assert error["loc"] == ["path", "item_id"]
    # Only these keys: never echo the submitted input back (it may be sensitive).
    assert set(error) == {"loc", "msg", "type"}


def test_unhandled_exception_returns_500_without_leaking_details(
    app: FastAPI, client: TestClient
) -> None:
    @app.get("/_test/boom")
    def _boom() -> None:
        raise RuntimeError("database password is hunter2")

    response = client.get("/_test/boom", headers={"X-Request-ID": "boom-1"})

    assert response.status_code == 500
    assert response.headers["content-type"] == PROBLEM
    assert response.headers["x-request-id"] == "boom-1"
    body = response.json()
    assert body["title"] == "Internal Server Error"
    assert body["request_id"] == "boom-1"
    assert "hunter2" not in response.text
    assert "RuntimeError" not in response.text
