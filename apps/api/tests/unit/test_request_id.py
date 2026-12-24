"""Every response carries an X-Request-ID so a user report, a log line and a
trace can be tied together."""

import re

import pytest
from fastapi.testclient import TestClient

UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def test_generates_request_id_when_absent(client: TestClient) -> None:
    response = client.get("/health")

    assert UUID4.match(response.headers["x-request-id"])


def test_each_request_gets_a_different_id(client: TestClient) -> None:
    first = client.get("/health").headers["x-request-id"]
    second = client.get("/health").headers["x-request-id"]

    assert first != second


def test_reuses_valid_incoming_request_id(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "web-7f3a.2_b"})

    assert response.headers["x-request-id"] == "web-7f3a.2_b"


@pytest.mark.parametrize(
    "bad_id",
    [
        "x" * 129,  # too long: log flooding
        "has spaces",
        "semi;colon",
        "",
    ],
)
def test_replaces_invalid_incoming_request_id(client: TestClient, bad_id: str) -> None:
    response = client.get("/health", headers={"X-Request-ID": bad_id})

    assert UUID4.match(response.headers["x-request-id"])


def test_request_id_present_on_error_responses(client: TestClient) -> None:
    response = client.get("/does-not-exist", headers={"X-Request-ID": "trace-me"})

    assert response.status_code == 404
    assert response.headers["x-request-id"] == "trace-me"
