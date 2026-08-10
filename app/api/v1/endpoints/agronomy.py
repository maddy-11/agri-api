"""Per-parcel agronomy records: analyses, costs, observations, soil tests."""
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Path, Query, Response, status
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession, Pagination
from app.core.exceptions import NotFoundError
from app.models import (
    FarmerAnalysis,
    FieldObservation,
    ParcelCost,
    SoilHealthRecord,
)
from app.schemas.common import Page
from app.schemas.parcel import (
    AnalysisCreate,
    AnalysisOut,
    CostCreate,
    CostOut,
    CostSummary,
    CostUpdate,
    ObservationCreate,
    ObservationOut,
    SoilRecordCreate,
    SoilRecordOut,
)
from app.services import parcel_service

router = APIRouter(tags=["agronomy"])

ParcelId = Annotated[int, Path(ge=1)]
RecordId = Annotated[int, Path(ge=1)]


async def _assert_owner(db, parcel_id: int, user_id: int) -> None:
    await parcel_service.get_owned(db, parcel_id, user_id)


# --- Analyses ------------------------------------------------------------


@router.get(
    "/farmer_parcels/{parcel_id}/analyses",
    response_model=Page[AnalysisOut],
    summary="List analyses for a parcel",
)
async def list_analyses(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession, page: Pagination
) -> Page[AnalysisOut]:
    await _assert_owner(db, parcel_id, user.id)
    where = (FarmerAnalysis.parcel_id == parcel_id, FarmerAnalysis.user_id == user.id)
    total = await db.scalar(select(func.count(FarmerAnalysis.id)).where(*where)) or 0
    rows = await db.scalars(
        select(FarmerAnalysis)
        .where(*where)
        .order_by(FarmerAnalysis.analysis_date.desc(), FarmerAnalysis.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return Page[AnalysisOut](
        items=[AnalysisOut.model_validate(r) for r in rows.all()],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post(
    "/farmer_parcels/{parcel_id}/analyses",
    response_model=AnalysisOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record an analysis result for a parcel",
)
async def create_analysis(
    parcel_id: ParcelId, payload: AnalysisCreate, user: CurrentUser, db: DbSession
) -> AnalysisOut:
    await _assert_owner(db, parcel_id, user.id)
    row = FarmerAnalysis(
        user_id=user.id,
        parcel_id=parcel_id,
        analysis_date=payload.analysis_date,
        analysis_data=payload.analysis_data,
    )
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return AnalysisOut.model_validate(row)


@router.get(
    "/farmer_parcels/{parcel_id}/analyses/latest",
    response_model=AnalysisOut,
    summary="Most recent analysis for a parcel",
)
async def latest_analysis(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession
) -> AnalysisOut:
    await _assert_owner(db, parcel_id, user.id)
    row = await db.scalar(
        select(FarmerAnalysis)
        .where(FarmerAnalysis.parcel_id == parcel_id, FarmerAnalysis.user_id == user.id)
        .order_by(FarmerAnalysis.analysis_date.desc(), FarmerAnalysis.id.desc())
    )
    if row is None:
        raise NotFoundError("No analysis recorded for this parcel.")
    return AnalysisOut.model_validate(row)


# --- Costs ---------------------------------------------------------------


@router.get(
    "/farmer_parcels/{parcel_id}/costs",
    response_model=Page[CostOut],
    summary="List costs booked against a parcel",
)
async def list_costs(
    parcel_id: ParcelId,
    user: CurrentUser,
    db: DbSession,
    page: Pagination,
    cost_type: Annotated[str | None, Query(max_length=50)] = None,
) -> Page[CostOut]:
    await _assert_owner(db, parcel_id, user.id)
    stmt = select(ParcelCost).where(
        ParcelCost.parcel_id == parcel_id, ParcelCost.user_id == user.id
    )
    if cost_type:
        stmt = stmt.where(ParcelCost.cost_type == cost_type)

    total = await db.scalar(
        select(func.count()).select_from(stmt.order_by(None).subquery())
    ) or 0
    rows = await db.scalars(
        stmt.order_by(ParcelCost.purchase_date.desc().nullslast(), ParcelCost.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return Page[CostOut](
        items=[CostOut.model_validate(r) for r in rows.all()],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post(
    "/farmer_parcels/{parcel_id}/costs",
    response_model=CostOut,
    status_code=status.HTTP_201_CREATED,
    summary="Book a cost against a parcel",
)
async def create_cost(
    parcel_id: ParcelId, payload: CostCreate, user: CurrentUser, db: DbSession
) -> CostOut:
    await _assert_owner(db, parcel_id, user.id)
    data = payload.model_dump()
    if data.get("total_cost") is None and None not in (
        data.get("quantity"),
        data.get("unit_price"),
    ):
        data["total_cost"] = data["quantity"] * data["unit_price"]

    row = ParcelCost(parcel_id=parcel_id, user_id=user.id, **data)
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return CostOut.model_validate(row)


@router.patch(
    "/parcel_costs/{cost_id}", response_model=CostOut, summary="Update a cost entry"
)
async def update_cost(
    cost_id: RecordId, payload: CostUpdate, user: CurrentUser, db: DbSession
) -> CostOut:
    row = await db.scalar(
        select(ParcelCost).where(
            ParcelCost.id == cost_id, ParcelCost.user_id == user.id
        )
    )
    if row is None:
        raise NotFoundError("Cost entry not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    await db.flush()
    await db.refresh(row)
    return CostOut.model_validate(row)


@router.delete(
    "/parcel_costs/{cost_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a cost entry",
)
async def delete_cost(cost_id: RecordId, user: CurrentUser, db: DbSession) -> Response:
    row = await db.scalar(
        select(ParcelCost).where(
            ParcelCost.id == cost_id, ParcelCost.user_id == user.id
        )
    )
    if row is None:
        raise NotFoundError("Cost entry not found.")
    await db.delete(row)
    await db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/farmer_parcels/{parcel_id}/costs/summary",
    response_model=CostSummary,
    summary="Total cost per type for a parcel",
)
async def cost_summary(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession
) -> CostSummary:
    await _assert_owner(db, parcel_id, user.id)
    rows = await db.execute(
        select(ParcelCost.cost_type, func.coalesce(func.sum(ParcelCost.total_cost), 0))
        .where(ParcelCost.parcel_id == parcel_id, ParcelCost.user_id == user.id)
        .group_by(ParcelCost.cost_type)
    )
    by_type = {ctype: Decimal(amount) for ctype, amount in rows.all()}
    return CostSummary(
        parcel_id=parcel_id,
        total=sum(by_type.values(), Decimal(0)),
        by_type=by_type,
    )


# --- Field observations --------------------------------------------------


@router.get(
    "/farmer_parcels/{parcel_id}/observations",
    response_model=Page[ObservationOut],
    summary="List field observations",
)
async def list_observations(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession, page: Pagination
) -> Page[ObservationOut]:
    await _assert_owner(db, parcel_id, user.id)
    where = (
        FieldObservation.parcel_id == parcel_id,
        FieldObservation.user_id == user.id,
    )
    total = await db.scalar(select(func.count(FieldObservation.id)).where(*where)) or 0
    rows = await db.scalars(
        select(FieldObservation)
        .where(*where)
        .order_by(
            FieldObservation.observation_date.desc(), FieldObservation.id.desc()
        )
        .limit(page.limit)
        .offset(page.offset)
    )
    return Page[ObservationOut](
        items=[ObservationOut.model_validate(r) for r in rows.all()],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post(
    "/farmer_parcels/{parcel_id}/observations",
    response_model=ObservationOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record a field observation",
)
async def create_observation(
    parcel_id: ParcelId, payload: ObservationCreate, user: CurrentUser, db: DbSession
) -> ObservationOut:
    await _assert_owner(db, parcel_id, user.id)
    row = FieldObservation(parcel_id=parcel_id, user_id=user.id, **payload.model_dump())
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return ObservationOut.model_validate(row)


# --- Soil health ---------------------------------------------------------


@router.get(
    "/farmer_parcels/{parcel_id}/soil",
    response_model=Page[SoilRecordOut],
    summary="List soil health records",
)
async def list_soil(
    parcel_id: ParcelId, user: CurrentUser, db: DbSession, page: Pagination
) -> Page[SoilRecordOut]:
    await _assert_owner(db, parcel_id, user.id)
    where = (
        SoilHealthRecord.parcel_id == parcel_id,
        SoilHealthRecord.user_id == user.id,
    )
    total = await db.scalar(select(func.count(SoilHealthRecord.id)).where(*where)) or 0
    rows = await db.scalars(
        select(SoilHealthRecord)
        .where(*where)
        .order_by(SoilHealthRecord.test_date.desc(), SoilHealthRecord.id.desc())
        .limit(page.limit)
        .offset(page.offset)
    )
    return Page[SoilRecordOut](
        items=[SoilRecordOut.model_validate(r) for r in rows.all()],
        total=total,
        limit=page.limit,
        offset=page.offset,
    )


@router.post(
    "/farmer_parcels/{parcel_id}/soil",
    response_model=SoilRecordOut,
    status_code=status.HTTP_201_CREATED,
    summary="Record a soil test result",
)
async def create_soil(
    parcel_id: ParcelId, payload: SoilRecordCreate, user: CurrentUser, db: DbSession
) -> SoilRecordOut:
    await _assert_owner(db, parcel_id, user.id)
    row = SoilHealthRecord(
        parcel_id=parcel_id, user_id=user.id, **payload.model_dump()
    )
    db.add(row)
    await db.flush()
    await db.refresh(row)
    return SoilRecordOut.model_validate(row)
