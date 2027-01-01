from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel

from prefs.core.auth import AuthenticatedUser

router = APIRouter(tags=["accounts"])


class Me(BaseModel):
    id: UUID
    email: str | None


@router.get("/me", operation_id="getMe")
def get_me(user: AuthenticatedUser) -> Me:
    return Me(id=user.id, email=user.email)
