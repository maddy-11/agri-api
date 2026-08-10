"""Alert history for the signed-in farmer."""
from typing import Annotated

from fastapi import APIRouter, Path, Query
from sqlalchemy import func, select, update

from app.api.deps import CurrentUser, DbSession, Pagination
from app.core.exceptions import NotFoundError
from app.models import AlertHistory
from app.schemas.common import Message, Page
from app.schemas.parcel import AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=Page[AlertOut], summary="List alerts")
async def list_alerts(
    user: CurrentUser,
    db: DbSession,
    page: Pagination,
    unread_only: Annotated[bool, Query()] = False,
    parcel_id: Annotated[int | None, Query(ge=1)] = None,
) -> Page[AlertOut]:
    stmt = select(AlertHistory).where(AlertHistory.user_id == user.id)
    if unread_only:
        stmt = stmt.where(AlertHistory.is_read.is_not(True))
    if parcel_id:
        stmt = stmt.where(AlertHistory.parcel_id == parcel_id)

    total = await db.scalar(
        select(func.count()).select_from(stmt.order_by(None).subquery())
    ) or 0
    rows = await db.scalars(
        stmt.order_by(AlertHistory.sent_at.desc().nullslast(), AlertHistory.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return Page[AlertOut](
        items=[AlertOut.model_validate(r) for r in rows.all()],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.get("/unread-count", summary="Number of unread alerts")
async def unread_count(user: CurrentUser, db: DbSession) -> dict[str, int]:
    count = await db.scalar(
        select(func.count(AlertHistory.id)).where(
            AlertHistory.user_id == user.id, AlertHistory.is_read.is_not(True)
        )
    )
    return {"unread": count or 0}


@router.patch("/{alert_id}/read", response_model=AlertOut, summary="Mark alert read")
async def mark_read(
    alert_id: Annotated[int, Path(ge=1)], user: CurrentUser, db: DbSession
) -> AlertOut:
    alert = await db.scalar(
        select(AlertHistory).where(
            AlertHistory.id == alert_id, AlertHistory.user_id == user.id
        )
    )
    if alert is None:
        raise NotFoundError("Alert not found.")
    alert.is_read = True
    await db.flush()
    await db.refresh(alert)
    return AlertOut.model_validate(alert)


@router.post("/read-all", response_model=Message, summary="Mark all alerts read")
async def mark_all_read(user: CurrentUser, db: DbSession) -> Message:
    result = await db.execute(
        update(AlertHistory)
        .where(AlertHistory.user_id == user.id, AlertHistory.is_read.is_not(True))
        .values(is_read=True)
    )
    return Message(message=f"{result.rowcount or 0} alert(s) marked as read.")
