"""Everything under /v1. Protected routes document their 401 here once."""

from http import HTTPStatus

from fastapi import APIRouter

from prefs.accounts.router import router as accounts_router
from prefs.core.errors import problem_response_doc

router = APIRouter(
    prefix="/v1",
    responses={HTTPStatus.UNAUTHORIZED: problem_response_doc("Missing or invalid access token")},
)
router.include_router(accounts_router)
