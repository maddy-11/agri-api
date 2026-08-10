"""Farmer parcel and per-parcel agronomy records."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from app.db.types import JSONColumn, StringArrayColumn
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class FarmerParcel(Base, TimestampMixin):
    __tablename__ = "farmer_parcels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str | None] = mapped_column(String(255))
    district: Mapped[str | None] = mapped_column(String(100))
    tehsil: Mapped[str | None] = mapped_column(String(100))
    village: Mapped[str | None] = mapped_column(String(100))
    ownership: Mapped[str | None] = mapped_column(String(50))
    crop_name: Mapped[str | None] = mapped_column(String(100))
    parcel_type: Mapped[str | None] = mapped_column(String(50))
    irrigation_source: Mapped[str | None] = mapped_column(String(100))
    soil_type: Mapped[str | None] = mapped_column(String(100))
    sowing_date: Mapped[date | None] = mapped_column(Date)
    previous_crop: Mapped[str | None] = mapped_column(String(100))
    water_availability: Mapped[str | None] = mapped_column(String(100))
    land_condition: Mapped[str | None] = mapped_column(String(100))
    fertilizer_used: Mapped[bool | None] = mapped_column(Boolean)
    fertilizer_type: Mapped[str | None] = mapped_column(String(100))
    last_spray_date: Mapped[date | None] = mapped_column(Date)
    issues_notes: Mapped[str | None] = mapped_column(Text)
    geojson: Mapped[dict | None] = mapped_column(JSONColumn)
    analysis_data: Mapped[dict | None] = mapped_column(JSONColumn)
    segmentation_data: Mapped[dict | None] = mapped_column(JSONColumn)
    orchard_yield_adjustment: Mapped[dict | None] = mapped_column(JSONColumn)
    is_hidden: Mapped[bool | None] = mapped_column(Boolean, default=False)

    user: Mapped["User"] = relationship(  # noqa: F821
        back_populates="parcels", lazy="noload", viewonly=True
    )


class FarmerAnalysis(Base, TimestampMixin):
    __tablename__ = "farmer_analysis"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    parcel_id: Mapped[int | None] = mapped_column(
        ForeignKey("farmer_parcels.id", ondelete="CASCADE"), index=True
    )
    analysis_date: Mapped[date] = mapped_column(Date, nullable=False)
    analysis_data: Mapped[dict | None] = mapped_column(JSONColumn)


class ParcelCost(Base, TimestampMixin):
    __tablename__ = "parcel_costs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parcel_id: Mapped[int | None] = mapped_column(
        ForeignKey("farmer_parcels.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    cost_type: Mapped[str] = mapped_column(String(50), nullable=False)
    item_name: Mapped[str | None] = mapped_column(String(255))
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(12, 3))
    unit: Mapped[str | None] = mapped_column(String(50))
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    total_cost: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    purchase_date: Mapped[date | None] = mapped_column(Date)
    supplier: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)


class FieldObservation(Base, TimestampMixin):
    __tablename__ = "field_observations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parcel_id: Mapped[int | None] = mapped_column(
        ForeignKey("farmer_parcels.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    observation_date: Mapped[date] = mapped_column(Date, nullable=False)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    observed_crop: Mapped[str | None] = mapped_column(String(100))
    crop_stage: Mapped[str | None] = mapped_column(String(100))
    field_condition: Mapped[str | None] = mapped_column(String(100))
    pest_disease_notes: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    photo_url: Mapped[str | None] = mapped_column(Text)
    observer_name: Mapped[str | None] = mapped_column(String(255))


class SoilHealthRecord(Base, TimestampMixin):
    __tablename__ = "soil_health_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    parcel_id: Mapped[int | None] = mapped_column(
        ForeignKey("farmer_parcels.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    test_date: Mapped[date] = mapped_column(Date, nullable=False)
    ph: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    nitrogen_ppm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    phosphorus_ppm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    potassium_ppm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    organic_matter_pct: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    ec_ds_m: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    texture: Mapped[str | None] = mapped_column(String(100))
    lab_name: Mapped[str | None] = mapped_column(String(255))
    recommendations: Mapped[str | None] = mapped_column(Text)


class AlertHistory(Base):
    __tablename__ = "alert_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    parcel_id: Mapped[int | None] = mapped_column(
        ForeignKey("farmer_parcels.id", ondelete="CASCADE"), index=True
    )
    alert_type: Mapped[str | None] = mapped_column(String(50))
    alert_severity: Mapped[str | None] = mapped_column(String(20))
    alert_message: Mapped[str | None] = mapped_column(Text)
    ndvi_value: Mapped[Decimal | None] = mapped_column(Numeric(6, 3))
    soil_moisture: Mapped[Decimal | None] = mapped_column(Numeric(6, 3))
    sent_via: Mapped[list[str] | None] = mapped_column(StringArrayColumn)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, server_default=func.now())
    is_read: Mapped[bool | None] = mapped_column(Boolean, default=False)


class DiseaseImage(Base, TimestampMixin):
    __tablename__ = "disease_images"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    analysis_id: Mapped[str | None] = mapped_column(String(64), index=True)
    crop_name: Mapped[str | None] = mapped_column(String(100))
    image_data: Mapped[str | None] = mapped_column(Text)
    image_filename: Mapped[str | None] = mapped_column(String(255))
    image_type: Mapped[str | None] = mapped_column(String(50))
    symptoms: Mapped[str | None] = mapped_column(Text)
    analysis_result: Mapped[dict | None] = mapped_column(JSONColumn)
