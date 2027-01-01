"""Folder name rules and the pagination cursor: pure logic, no database."""

import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from prefs.catalog.schemas import FolderCreate, FolderUpdate
from prefs.core.pagination import Cursor, InvalidCursorError


@pytest.mark.parametrize("model", [FolderCreate, FolderUpdate])
def test_name_is_trimmed(model: type[FolderCreate] | type[FolderUpdate]) -> None:
    assert model(name="  Candy  ").name == "Candy"


def test_name_is_unicode_normalized() -> None:
    # "é" typed as e + combining accent must equal the single-character "é",
    # or the same-looking name could exist twice.
    decomposed = "Cafe\u0301"

    assert FolderCreate(name=decomposed).name == "Caf\u00e9"


def test_name_keeps_inner_spaces_and_emoji() -> None:
    assert FolderCreate(name="Sour candy 🍬").name == "Sour candy 🍬"


@pytest.mark.parametrize(
    "bad_name",
    [
        "",
        "   ",
        "x" * 61,
        "line\nbreak",
        "tab\there",
        "null\x00byte",
        "bell\x07",
    ],
)
def test_invalid_names_are_rejected(bad_name: str) -> None:
    with pytest.raises(ValidationError):
        FolderCreate(name=bad_name)


def test_sixty_characters_is_allowed() -> None:
    assert len(FolderCreate(name="x" * 60).name) == 60


def test_unknown_fields_are_rejected() -> None:
    # Clients cannot sneak in owner_id or visibility.
    with pytest.raises(ValidationError):
        FolderCreate.model_validate({"name": "Candy", "owner_id": str(uuid.uuid4())})


def test_cursor_round_trips() -> None:
    cursor = Cursor(created_at=datetime(2027, 1, 1, 12, 30, 0, 123456, tzinfo=UTC), id=uuid.uuid4())

    assert Cursor.decode(cursor.encode()) == cursor


def test_cursor_is_opaque_url_safe_text() -> None:
    encoded = Cursor(created_at=datetime.now(UTC), id=uuid.uuid4()).encode()

    assert encoded.isascii()
    assert not set(encoded) & set("+/=&?# ")


@pytest.mark.parametrize("bad", ["", "not-base64!", "e30", "eyJ0IjoieCJ9", "a" * 2000])
def test_tampered_cursor_is_rejected(bad: str) -> None:
    with pytest.raises(InvalidCursorError):
        Cursor.decode(bad)
