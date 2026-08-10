"""Farmer parcel endpoints (mobile contract: /farmer_parcels)."""
from typing import Annotated, Any

from fastapi import APIRouter, Path, Query, Response, status

from app.api.deps import CurrentUser, DbSession, Pagination
from app.schemas.common import Page
from app.schemas.parcel import (
    ParcelCreate,
    ParcelOut,
    ParcelReplace,
    ParcelUpdate,
)
from app.services import parcel_service

router = APIRouter(prefix="/farmer_parcels", tags=["parcels"])

ParcelId = Annotated[int, Path(ge=1, description="Parcel id owned by the caller")]


@router.get("", response_model=Page[ParcelOut], summary="List the caller's parcels")
async def list_parcels(
    user: CurrentUser,
    db: DbSession,
    page: Pagination,
    include_hidden: Annotated[bool, Query()] = False,
    search: Annotated[str | None, Query(max_length=255)] = None,
    crop_name: Annotated[str | None, Query(max_length=100)] = None,
    district: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[ParcelOut]:
    rows, total = await parcel_service.list_parcels(
        db,
        user.id,
        limit=page.limit,
        offset=page.offset,
        include_hidden=include_hidden,
        search=search,
        crop_name=crop_name,
        district=district,
    )
    return Page[ParcelOut](
        items=[ParcelOut.model_validate(r) for r in rows],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/stats", summary="Parcel counts for the caller")
async def parcel_stats(user: CurrentUser, db: DbSession) -> dict[str, Any]:
    return await parcel_service.stats(db, user.id)


@router.post(
    "",
    response_model=ParcelOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a parcel",
)
async def create_parcel(
    payload: ParcelCreate, user: CurrentUser, db: DbSession
) -> ParcelOut:
    parcel = await parcel_service.create(db, user.id, payload)
    return ParcelOut.model_validate(parcel)


@router.get("/{parcel_id}", response_model=ParcelOut, summary="Fetch one parcel")
async def get_parcel(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession
) -> ParcelOut:
    parcel = await parcel_service.get_owned(db, parcel_id, user.id)
    return ParcelOut.model_validate(parcel)


@router.put(
    "/{parcel_id}",
    response_model=ParcelOut,
    summary="Full update of a parcel",
    description=(
        "Replaces the parcel with the supplied body — omitted optional fields are "
        "cleared. Returns 404 when the parcel does not exist or is not owned by "
        "the caller."
    ),
)
async def replace_parcel(
    parcel_id: ParcelId, payload: ParcelReplace, user: CurrentUser, db: DbSession
) -> ParcelOut:
    parcel = await parcel_service.replace(db, parcel_id, user.id, payload)
    return ParcelOut.model_validate(parcel)


@router.patch(
    "/{parcel_id}", response_model=ParcelOut, summary="Partial update of a parcel"
)
async def update_parcel(
    parcel_id: ParcelId, payload: ParcelUpdate, user: CurrentUser, db: DbSession
) -> ParcelOut:
    parcel = await parcel_service.update(db, parcel_id, user.id, payload)
    return ParcelOut.model_validate(parcel)


@router.patch(
    "/{parcel_id}/hide",
    response_model=ParcelOut,
    summary="Soft-delete a parcel (is_hidden = true)",
)
async def hide_parcel(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession
) -> ParcelOut:
    parcel = await parcel_service.set_hidden(db, parcel_id, user.id, True)
    return ParcelOut.model_validate(parcel)


@router.patch(
    "/{parcel_id}/unhide", response_model=ParcelOut, summary="Restore a hidden parcel"
)
async def unhide_parcel(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession
) -> ParcelOut:
    parcel = await parcel_service.set_hidden(db, parcel_id, user.id, False)
    return ParcelOut.model_validate(parcel)


@router.delete(
    "/{parcel_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete a parcel",
)
async def delete_parcel(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession
) -> Response:
    await parcel_service.delete(db, parcel_id, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
