"""Parcel CRUD and ownership enforcement."""
import logging
from typing import Any, Sequence

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models import FarmerParcel
from app.schemas.parcel import ParcelCreate, ParcelReplace, ParcelUpdate

logger = logging.getLogger(__name__)


async def _count(db: AsyncSession, stmt: Select) -> int:
    return await db.scalar(
        select(func.count()).select_from(stmt.order_by(None).subquery())
    ) or 0


async def list_parcels(
    db: AsyncSession,
    user_id: int,
    *,
    limit: int,
    offset: int,
    include_hidden: bool = False,
    search: str | None = None,
    crop_name: str | None = None,
    district: str | None = None,
) -> tuple[Sequence[FarmerParcel], int]:
    stmt = select(FarmerParcel).where(FarmerParcel.user_id == user_id)
    if not include_hidden:
        stmt = stmt.where(FarmerParcel.is_hidden.is_not(True))
    if crop_name:
        stmt = stmt.where(FarmerParcel.crop_name.ilike(crop_name))
    if district:
        stmt = stmt.where(FarmerParcel.district.ilike(district))
    if search:
        stmt = stmt.where(FarmerParcel.name.ilike(f"%{search}%"))

    total = await _count(db, stmt)
    rows = await db.scalars(
        stmt.order_by(FarmerParcel.created_at.desc().nullslast(), FarmerParcel.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return rows.all(), total


async def get_owned(
    db: AsyncSession, parcel_id: int, user_id: int, *, include_hidden: bool = True
) -> FarmerParcel:
    """Fetch a parcel, 404-ing when it is missing or owned by someone else.

    Ownership failures deliberately return 404 rather than 403 so the API does
    not disclose that another farmer's parcel id exists.
    """
    stmt = select(FarmerParcel).where(
        FarmerParcel.id == parcel_id, FarmerParcel.user_id == user_id
    )
    if not include_hidden:
        stmt = stmt.where(FarmerParcel.is_hidden.is_not(True))

    parcel = await db.scalar(stmt)
    if parcel is None:
        raise NotFoundError("Parcel not found.")
    return parcel


async def create(
    db: AsyncSession, user_id: int, payload: ParcelCreate
) -> FarmerParcel:
    parcel = FarmerParcel(user_id=user_id, is_hidden=False, **payload.model_dump())
    db.add(parcel)
    await db.flush()
    await db.refresh(parcel)
    logger.info("Created parcel id=%s for user=%s", parcel.id, user_id)
    return parcel


async def replace(
    db: AsyncSession, parcel_id: int, user_id: int, payload: ParcelReplace
) -> FarmerParcel:
    """PUT semantics: every writable field is overwritten, omitted ones cleared."""
    parcel = await get_owned(db, parcel_id, user_id)
    for field, value in payload.model_dump().items():
        setattr(parcel, field, value)
    await db.flush()
    await db.refresh(parcel)
    return parcel


async def update(
    db: AsyncSession, parcel_id: int, user_id: int, payload: ParcelUpdate
) -> FarmerParcel:
    parcel = await get_owned(db, parcel_id, user_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(parcel, field, value)
    await db.flush()
    await db.refresh(parcel)
    return parcel


async def set_hidden(
    db: AsyncSession, parcel_id: int, user_id: int, hidden: bool
) -> FarmerParcel:
    parcel = await get_owned(db, parcel_id, user_id)
    parcel.is_hidden = hidden
    await db.flush()
    await db.refresh(parcel)
    return parcel


async def delete(db: AsyncSession, parcel_id: int, user_id: int) -> None:
    parcel = await get_owned(db, parcel_id, user_id)
    await db.delete(parcel)
    await db.flush()


async def stats(db: AsyncSession, user_id: int) -> dict[str, Any]:
    base = select(FarmerParcel).where(
        FarmerParcel.user_id == user_id, FarmerParcel.is_hidden.is_not(True)
    )
    total = await _count(db, base)
    by_crop = await db.execute(
        select(FarmerParcel.crop_name, func.count())
        .where(FarmerParcel.user_id == user_id, FarmerParcel.is_hidden.is_not(True))
        .group_by(FarmerParcel.crop_name)
    )
    return {
        "total_parcels": total,
        "by_crop": {crop or "unspecified": count for crop, count in by_crop.all()},
    }
