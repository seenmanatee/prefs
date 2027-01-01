"""Request and response shapes for folders (also the OpenAPI contract)."""

import unicodedata
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, StringConstraints


def _normalize(value: Any) -> Any:
    # One canonical form, so "é" typed two different ways is one name. Trim
    # here, before the length check, so "   " counts as empty.
    return unicodedata.normalize("NFC", value).strip() if isinstance(value, str) else value


def _no_control_characters(value: str) -> str:
    if any(unicodedata.category(ch) == "Cc" for ch in value):
        raise ValueError("Folder names cannot contain control characters.")
    return value


FolderName = Annotated[
    str,
    BeforeValidator(_normalize),
    StringConstraints(min_length=1, max_length=60),
    AfterValidator(_no_control_characters),
]


class FolderCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: FolderName


class FolderUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: FolderName


class Folder(BaseModel):
    id: UUID
    name: str
    visibility: Literal["private"]
    created_at: datetime
    updated_at: datetime


class FolderPage(BaseModel):
    data: list[Folder]
    next_cursor: str | None
