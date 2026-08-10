"""Parcel and agronomy record schemas."""
from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMModel

Str100 = Annotated[str, Field(max_length=100)]


class GeoJSONMixin:
    @staticmethod
    def _check_geojson(value: dict[str, Any] | None) -> dict[str, Any] | None:
        if value is None:
            return None
        gtype = value.get("type")
        if gtype not in {"Feature", "FeatureCollection", "Polygon", "MultiPolygon"}:
            raise ValueError(
                "geojson must be a Feature, FeatureCollection, Polygon or MultiPolygon"
            )
        if gtype == "Feature" and "geometry" not in value:
            raise ValueError("geojson Feature must contain a geometry")
        return value


class ParcelBase(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=255)]
    district: Str100 | None = None
    tehsil: Str100 | None = None
    village: Str100 | None = None
    crop_name: Str100 | None = None
    ownership: Str100 | None = None
    parcel_type: Str100 | None = None
    irrigation_source: Str100 | None = None
    soil_type: Str100 | None = None
    sowing_date: date | None = None
    previous_crop: Str100 | None = None
    water_availability: Str100 | None = None
    land_condition: Str100 | None = None
    fertilizer_used: bool | None = None
    fertilizer_type: Str100 | None = None
    last_spray_date: date | None = None
    issues_notes: str | None = None
    geojson: dict[str, Any] | None = None
    analysis_data: dict[str, Any] | None = None
    segmentation_data: dict[str, Any] | None = None
    orchard_yield_adjustment: dict[str, Any] | None = None

    @field_validator("geojson")
    @classmethod
    def _geojson(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        return GeoJSONMixin._check_geojson(v)


class ParcelCreate(ParcelBase):
    """POST /farmer_parcels"""


class ParcelReplace(ParcelBase):
    """PUT /farmer_parcels/{id} — full update; same body as create."""


class ParcelUpdate(BaseModel):
    """PATCH /farmer_parcels/{id} — partial update."""

    name: Annotated[str, Field(min_length=1, max_length=255)] | None = None
    district: Str100 | None = None
    tehsil: Str100 | None = None
    village: Str100 | None = None
    crop_name: Str100 | None = None
    ownership: Str100 | None = None
    parcel_type: Str100 | None = None
    irrigation_source: Str100 | None = None
    soil_type: Str100 | None = None
    sowing_date: date | None = None
    previous_crop: Str100 | None = None
    water_availability: Str100 | None = None
    land_condition: Str100 | None = None
    fertilizer_used: bool | None = None
    fertilizer_type: Str100 | None = None
    last_spray_date: date | None = None
    issues_notes: str | None = None
    geojson: dict[str, Any] | None = None
    analysis_data: dict[str, Any] | None = None
    segmentation_data: dict[str, Any] | None = None
    orchard_yield_adjustment: dict[str, Any] | None = None

    @field_validator("geojson")
    @classmethod
    def _geojson(cls, v: dict[str, Any] | None) -> dict[str, Any] | None:
        return GeoJSONMixin._check_geojson(v)


class ParcelOut(ORMModel):
    id: int
    user_id: int | None = None
    name: str | None = None
    district: str | None = None
    tehsil: str | None = None
    village: str | None = None
    ownership: str | None = None
    crop_name: str | None = None
    parcel_type: str | None = None
    irrigation_source: str | None = None
    soil_type: str | None = None
    sowing_date: date | None = None
    previous_crop: str | None = None
    water_availability: str | None = None
    land_condition: str | None = None
    fertilizer_used: bool | None = None
    fertilizer_type: str | None = None
    last_spray_date: date | None = None
    issues_notes: str | None = None
    geojson: dict[str, Any] | None = None
    analysis_data: dict[str, Any] | None = None
    segmentation_data: dict[str, Any] | None = None
    orchard_yield_adjustment: dict[str, Any] | None = None
    is_hidden: bool | None = None
    created_at: datetime | None = None


# --- Analysis ------------------------------------------------------------


class AnalysisCreate(BaseModel):
    parcel_id: int | None = None
    analysis_date: date
    analysis_data: dict[str, Any] | None = None


class AnalysisOut(ORMModel):
    id: int
    user_id: int | None = None
    parcel_id: int | None = None
    analysis_date: date
    analysis_data: dict[str, Any] | None = None
    created_at: datetime | None = None


# --- Costs ---------------------------------------------------------------

CostType = Literal[
    "seed", "fertilizer", "pesticide", "labour", "machinery", "irrigation", "other"
]


class CostCreate(BaseModel):
    cost_type: CostType
    item_name: Annotated[str, Field(max_length=255)] | None = None
    quantity: Decimal | None = Field(None, ge=0)
    unit: Annotated[str, Field(max_length=50)] | None = None
    unit_price: Decimal | None = Field(None, ge=0)
    total_cost: Decimal | None = Field(None, ge=0)
    purchase_date: date | None = None
    supplier: Annotated[str, Field(max_length=255)] | None = None
    notes: str | None = None


class CostUpdate(CostCreate):
    cost_type: CostType | None = None


class CostOut(ORMModel):
    id: int
    parcel_id: int | None = None
    user_id: int | None = None
    cost_type: str
    item_name: str | None = None
    quantity: Decimal | None = None
    unit: str | None = None
    unit_price: Decimal | None = None
    total_cost: Decimal | None = None
    purchase_date: date | None = None
    supplier: str | None = None
    notes: str | None = None
    created_at: datetime | None = None


class CostSummary(BaseModel):
    parcel_id: int
    total: Decimal
    by_type: dict[str, Decimal]


# --- Observations --------------------------------------------------------


class ObservationCreate(BaseModel):
    observation_date: date
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    observed_crop: Str100 | None = None
    crop_stage: Str100 | None = None
    field_condition: Str100 | None = None
    pest_disease_notes: str | None = None
    notes: str | None = None
    photo_url: str | None = None
    observer_name: Annotated[str, Field(max_length=255)] | None = None


class ObservationOut(ORMModel):
    id: int
    parcel_id: int | None = None
    user_id: int | None = None
    observation_date: date
    latitude: float | None = None
    longitude: float | None = None
    observed_crop: str | None = None
    crop_stage: str | None = None
    field_condition: str | None = None
    pest_disease_notes: str | None = None
    notes: str | None = None
    photo_url: str | None = None
    observer_name: str | None = None
    created_at: datetime | None = None


# --- Soil health ---------------------------------------------------------


class SoilRecordCreate(BaseModel):
    test_date: date
    ph: Decimal | None = Field(None, ge=0, le=14)
    nitrogen_ppm: Decimal | None = Field(None, ge=0)
    phosphorus_ppm: Decimal | None = Field(None, ge=0)
    potassium_ppm: Decimal | None = Field(None, ge=0)
    organic_matter_pct: Decimal | None = Field(None, ge=0, le=100)
    ec_ds_m: Decimal | None = Field(None, ge=0)
    texture: Str100 | None = None
    lab_name: Annotated[str, Field(max_length=255)] | None = None
    recommendations: str | None = None


class SoilRecordOut(ORMModel):
    id: int
    parcel_id: int | None = None
    user_id: int | None = None
    test_date: date
    ph: Decimal | None = None
    nitrogen_ppm: Decimal | None = None
    phosphorus_ppm: Decimal | None = None
    potassium_ppm: Decimal | None = None
    organic_matter_pct: Decimal | None = None
    ec_ds_m: Decimal | None = None
    texture: str | None = None
    lab_name: str | None = None
    recommendations: str | None = None
    created_at: datetime | None = None


# --- Alerts --------------------------------------------------------------


class AlertOut(ORMModel):
    id: int
    user_id: int | None = None
    parcel_id: int | None = None
    alert_type: str | None = None
    alert_severity: str | None = None
    alert_message: str | None = None
    ndvi_value: Decimal | None = None
    soil_moisture: Decimal | None = None
    sent_via: list[str] | None = None
    sent_at: datetime | None = None
    is_read: bool | None = None
