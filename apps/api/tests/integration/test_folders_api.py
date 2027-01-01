"""Folders over HTTP, against a real migrated Postgres.

The cross-user tests here are Phase 1's "Done when": user A cannot see or
change anything of user B's. The RLS tests (test_folders_rls.py) prove the
database would stop it even if this code forgot to.
"""

import uuid
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from prefs.core.auth import TokenVerifier
from prefs.core.config import Settings
from prefs.main import create_app
from tests.auth_helpers import KeyPair, bearer, claims, sign

pytestmark = pytest.mark.integration

PROBLEM = "application/problem+json"

type AuthHeaders = Callable[[uuid.UUID], dict[str, str]]


@pytest.fixture
def api(db: str, token_verifier: TokenVerifier) -> Iterator[TestClient]:
    settings = Settings(
        database_url=db, redis_url="redis://unused", supabase_url="http://auth.test"
    )
    with TestClient(create_app(settings, token_verifier=token_verifier)) as client:
        yield client


@pytest.fixture
def auth(signing_key: KeyPair) -> AuthHeaders:
    return lambda user_id: bearer(sign(claims(user_id), signing_key))


@pytest.fixture
def alice() -> uuid.UUID:
    return uuid.uuid4()


@pytest.fixture
def bob() -> uuid.UUID:
    return uuid.uuid4()


def _create(api: TestClient, headers: dict[str, str], name: str) -> dict[str, str]:
    response = api.post("/v1/folders", json={"name": name}, headers=headers)
    assert response.status_code == 201, response.text
    body: dict[str, str] = response.json()
    return body


# ---- create -------------------------------------------------------------


def test_create_returns_the_folder_and_its_location(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    response = api.post("/v1/folders", json={"name": "  Candy "}, headers=auth(alice))

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Candy"
    assert body["visibility"] == "private"
    assert set(body) == {"id", "name", "visibility", "created_at", "updated_at"}
    assert response.headers["location"] == f"/v1/folders/{body['id']}"


def test_duplicate_name_ignoring_case_is_409(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    _create(api, auth(alice), "Candy")

    response = api.post("/v1/folders", json={"name": "CANDY"}, headers=auth(alice))

    assert response.status_code == 409
    assert response.headers["content-type"] == PROBLEM
    assert response.json()["detail"] == "You already have a folder with that name."


def test_invalid_name_is_422(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    response = api.post("/v1/folders", json={"name": "   "}, headers=auth(alice))

    assert response.status_code == 422


# ---- list ---------------------------------------------------------------


def test_list_starts_empty(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    response = api.get("/v1/folders", headers=auth(alice))

    assert response.status_code == 200
    assert response.json() == {"data": [], "next_cursor": None}


def test_list_pages_through_every_folder_exactly_once_in_creation_order(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    names = [f"Folder {i}" for i in range(5)]
    for name in names:
        _create(api, auth(alice), name)

    seen: list[str] = []
    cursor: str | None = None
    pages = 0
    while True:
        params: dict[str, str | int] = {"limit": 2}
        if cursor:
            params["cursor"] = cursor
        page = api.get("/v1/folders", params=params, headers=auth(alice)).json()
        seen += [f["name"] for f in page["data"]]
        pages += 1
        cursor = page["next_cursor"]
        if cursor is None:
            break

    assert seen == names
    assert pages == 3


@pytest.mark.parametrize("limit", [0, 101, -1])
def test_list_limit_is_bounded(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID, limit: int
) -> None:
    response = api.get("/v1/folders", params={"limit": limit}, headers=auth(alice))

    assert response.status_code == 422


def test_list_rejects_a_tampered_cursor_with_400(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    response = api.get("/v1/folders", params={"cursor": "garbage"}, headers=auth(alice))

    assert response.status_code == 400
    assert response.headers["content-type"] == PROBLEM


# ---- get, rename, delete ------------------------------------------------


def test_get_returns_the_folder(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    folder = _create(api, auth(alice), "Candy")

    response = api.get(f"/v1/folders/{folder['id']}", headers=auth(alice))

    assert response.status_code == 200
    assert response.json() == folder


def test_get_unknown_folder_is_404(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    response = api.get(f"/v1/folders/{uuid.uuid4()}", headers=auth(alice))

    assert response.status_code == 404
    assert response.headers["content-type"] == PROBLEM
    assert response.json()["detail"] == "Folder not found."


def test_malformed_folder_id_is_422(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    response = api.get("/v1/folders/not-a-uuid", headers=auth(alice))

    assert response.status_code == 422


def test_rename(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    folder = _create(api, auth(alice), "Candy")

    response = api.patch(
        f"/v1/folders/{folder['id']}", json={"name": "Sweets"}, headers=auth(alice)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Sweets"
    assert body["created_at"] == folder["created_at"]
    assert body["updated_at"] > folder["updated_at"]


def test_rename_can_change_only_the_case(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    folder = _create(api, auth(alice), "candy")

    response = api.patch(f"/v1/folders/{folder['id']}", json={"name": "Candy"}, headers=auth(alice))

    assert response.status_code == 200
    assert response.json()["name"] == "Candy"


def test_rename_to_another_folders_name_is_409(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    _create(api, auth(alice), "Candy")
    folder = _create(api, auth(alice), "Snacks")

    response = api.patch(f"/v1/folders/{folder['id']}", json={"name": "candy"}, headers=auth(alice))

    assert response.status_code == 409


def test_delete_hides_the_folder_and_frees_its_name(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    folder = _create(api, auth(alice), "Candy")

    response = api.delete(f"/v1/folders/{folder['id']}", headers=auth(alice))

    assert response.status_code == 204
    assert response.content == b""
    assert api.get(f"/v1/folders/{folder['id']}", headers=auth(alice)).status_code == 404
    assert api.get("/v1/folders", headers=auth(alice)).json()["data"] == []
    _create(api, auth(alice), "Candy")


def test_delete_twice_is_404(api: TestClient, auth: AuthHeaders, alice: uuid.UUID) -> None:
    folder = _create(api, auth(alice), "Candy")
    api.delete(f"/v1/folders/{folder['id']}", headers=auth(alice))

    response = api.delete(f"/v1/folders/{folder['id']}", headers=auth(alice))

    assert response.status_code == 404


def test_renaming_a_deleted_folder_is_404(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID
) -> None:
    folder = _create(api, auth(alice), "Candy")
    api.delete(f"/v1/folders/{folder['id']}", headers=auth(alice))

    response = api.patch(f"/v1/folders/{folder['id']}", json={"name": "X"}, headers=auth(alice))

    assert response.status_code == 404


# ---- authentication -----------------------------------------------------


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/v1/folders"),
        ("POST", "/v1/folders"),
        ("GET", f"/v1/folders/{uuid.uuid4()}"),
        ("PATCH", f"/v1/folders/{uuid.uuid4()}"),
        ("DELETE", f"/v1/folders/{uuid.uuid4()}"),
    ],
)
def test_every_folder_endpoint_requires_a_token(api: TestClient, method: str, path: str) -> None:
    response = api.request(method, path, json={"name": "x"})

    assert response.status_code == 401


# ---- cross-user: Phase 1 "Done when" ------------------------------------


def test_other_users_folders_never_appear_in_my_list(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID, bob: uuid.UUID
) -> None:
    _create(api, auth(alice), "Alice's candy")
    _create(api, auth(bob), "Bob's snacks")

    names = [f["name"] for f in api.get("/v1/folders", headers=auth(bob)).json()["data"]]

    assert names == ["Bob's snacks"]


@pytest.mark.parametrize(
    ("method", "body"),
    [("GET", None), ("PATCH", {"name": "Hacked"}), ("DELETE", None)],
)
def test_other_users_folder_is_404_and_untouched(
    api: TestClient,
    auth: AuthHeaders,
    alice: uuid.UUID,
    bob: uuid.UUID,
    method: str,
    body: dict[str, str] | None,
) -> None:
    folder = _create(api, auth(alice), "Alice's candy")

    response = api.request(method, f"/v1/folders/{folder['id']}", json=body, headers=auth(bob))

    # 404, not 403: Bob must not even learn that the folder exists.
    assert response.status_code == 404
    still_there = api.get(f"/v1/folders/{folder['id']}", headers=auth(alice))
    assert still_there.json() == folder


def test_not_found_and_forbidden_look_identical(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID, bob: uuid.UUID
) -> None:
    folder = _create(api, auth(alice), "Alice's candy")

    theirs = api.get(f"/v1/folders/{folder['id']}", headers=auth(bob)).json()
    missing = api.get(f"/v1/folders/{uuid.uuid4()}", headers=auth(bob)).json()

    for body in (theirs, missing):
        body.pop("instance")
        body.pop("request_id")
    assert theirs == missing


def test_two_users_can_use_the_same_name(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID, bob: uuid.UUID
) -> None:
    _create(api, auth(alice), "Candy")

    _create(api, auth(bob), "Candy")


def test_can_rename_to_a_name_only_another_user_has(
    api: TestClient, auth: AuthHeaders, alice: uuid.UUID, bob: uuid.UUID
) -> None:
    # Bob's "Candy" must not block Alice (and Alice must not learn it exists).
    _create(api, auth(bob), "Candy")
    folder = _create(api, auth(alice), "Sweets")

    response = api.patch(f"/v1/folders/{folder['id']}", json={"name": "Candy"}, headers=auth(alice))

    assert response.status_code == 200
