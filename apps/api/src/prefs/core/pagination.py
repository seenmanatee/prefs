"""Cursor ("keyset") pagination.

Offset paging (`?page=3`) skips or repeats rows when items are added while
someone pages, and gets slower as the offset grows. A cursor instead says
"continue after this row" using the sort key (created_at, id), which an index
serves directly.

The cursor is opaque to clients (base64 of a tiny JSON object). It is not
signed: a forged cursor can only move the starting point within the caller's
own rows, because every query is still filtered by owner (and by RLS).
"""

import base64
import binascii
import json
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

_MAX_ENCODED_LENGTH = 200


class InvalidCursorError(ValueError):
    pass


@dataclass(frozen=True)
class Cursor:
    created_at: datetime
    id: UUID

    def encode(self) -> str:
        raw = json.dumps(
            {"t": self.created_at.isoformat(), "id": str(self.id)}, separators=(",", ":")
        ).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    @classmethod
    def decode(cls, value: str) -> Cursor:
        if not value or len(value) > _MAX_ENCODED_LENGTH:
            raise InvalidCursorError
        try:
            raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
            data = json.loads(raw)
            created_at = datetime.fromisoformat(data["t"])
            cursor_id = UUID(data["id"])
        except (binascii.Error, UnicodeDecodeError, ValueError, KeyError, TypeError) as exc:
            raise InvalidCursorError from exc
        if created_at.tzinfo is None:
            raise InvalidCursorError
        return cls(created_at=created_at, id=cursor_id)
