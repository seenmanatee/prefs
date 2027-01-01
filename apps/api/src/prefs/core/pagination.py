from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


class InvalidCursorError(Exception):
    pass


@dataclass(frozen=True)
class Cursor:
    created_at: datetime
    id: UUID

    def encode(self) -> str:
        raise NotImplementedError

    @classmethod
    def decode(cls, value: str) -> Cursor:
        raise NotImplementedError
