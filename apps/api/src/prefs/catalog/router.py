"""HTTP for folders: parsing, status codes and headers only."""

from http import HTTPStatus
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response

from prefs.catalog.schemas import Folder, FolderCreate, FolderPage, FolderUpdate
from prefs.catalog.service import FolderService
from prefs.core.auth import AuthenticatedUser
from prefs.core.db import UserSession
from prefs.core.errors import problem_response_doc

router = APIRouter(prefix="/folders", tags=["folders"])

type Responses = dict[int | str, dict[str, Any]]

_NOT_FOUND: Responses = {404: problem_response_doc("No such folder (or not yours)")}
_CONFLICT: Responses = {409: problem_response_doc("You already have a folder with that name")}


def get_folder_service(user: AuthenticatedUser, session: UserSession) -> FolderService:
    return FolderService(session, user.id)


Service = Annotated[FolderService, Depends(get_folder_service)]


@router.get(
    "",
    operation_id="listFolders",
    responses={400: problem_response_doc("Invalid cursor")},
)
async def list_folders(
    service: Service,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> FolderPage:
    return await service.list(limit=limit, cursor=cursor)


@router.post("", status_code=HTTPStatus.CREATED, operation_id="createFolder", responses=_CONFLICT)
async def create_folder(body: FolderCreate, service: Service, response: Response) -> Folder:
    folder = await service.create(body)
    response.headers["Location"] = f"/v1/folders/{folder.id}"
    return folder


@router.get("/{folder_id}", operation_id="getFolder", responses=_NOT_FOUND)
async def get_folder(folder_id: UUID, service: Service) -> Folder:
    return await service.get(folder_id)


@router.patch("/{folder_id}", operation_id="renameFolder", responses={**_NOT_FOUND, **_CONFLICT})
async def rename_folder(folder_id: UUID, body: FolderUpdate, service: Service) -> Folder:
    return await service.rename(folder_id, body)


@router.delete(
    "/{folder_id}",
    status_code=HTTPStatus.NO_CONTENT,
    operation_id="deleteFolder",
    responses=_NOT_FOUND,
)
async def delete_folder(folder_id: UUID, service: Service) -> None:
    await service.delete(folder_id)
