"""User, OTP verification and alert-preference models."""
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from app.db.types import JSONColumn
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str | None] = mapped_column(String(50), default="farmer")

    is_verified: Mapped[bool | None] = mapped_column(Boolean, default=False)
    verification_code: Mapped[str | None] = mapped_column(String(10))
    verification_expires: Mapped[datetime | None] = mapped_column(DateTime)

    payment_plan: Mapped[str | None] = mapped_column(String(50))
    payment_received: Mapped[int | None] = mapped_column(Integer)

    # `phone_number` is the mobile number surfaced as `mobile` in the API.
    phone_number: Mapped[str | None] = mapped_column(String(20))
    profile_picture: Mapped[str | None] = mapped_column(Text)

    # Farmer profile fields (PATCH /auth/me).
    cnic: Mapped[str | None] = mapped_column(String(15))
    gender: Mapped[str | None] = mapped_column(String(20))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    province: Mapped[str | None] = mapped_column(String(100))
    district: Mapped[str | None] = mapped_column(String(100))
    tehsil: Mapped[str | None] = mapped_column(String(100))
    village: Mapped[str | None] = mapped_column(String(100))
    permanent_address: Mapped[str | None] = mapped_column(Text)

    parcels: Mapped[list["FarmerParcel"]] = relationship(  # noqa: F821
        back_populates="user", lazy="selectin", viewonly=True
    )

    @property
    def mobile(self) -> str | None:
        return self.phone_number

    @property
    def has_profile_photo(self) -> bool:
        return bool(self.profile_picture)


class SmsVerification(Base, TimestampMixin):
    __tablename__ = "sms_verification"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    phone_number: Mapped[str | None] = mapped_column(String(20))
    verification_code: Mapped[str | None] = mapped_column(String(10))
    is_verified: Mapped[bool | None] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)


class UserAlertPreference(Base, TimestampMixin):
    __tablename__ = "user_alert_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE")
    )
    email_alerts: Mapped[bool | None] = mapped_column(Boolean, default=True)
    sms_alerts: Mapped[bool | None] = mapped_column(Boolean, default=False)
    phone_number: Mapped[str | None] = mapped_column(String(20))
    alert_frequency: Mapped[str | None] = mapped_column(String(20), default="daily")
    alert_types: Mapped[list | None] = mapped_column(JSONColumn)
    last_sent: Mapped[datetime | None] = mapped_column(DateTime)
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class AuditLog(Base, TimestampMixin):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event: Mapped[str] = mapped_column(String(100), nullable=False)
    user_id: Mapped[int | None] = mapped_column(Integer)
    request_id: Mapped[str | None] = mapped_column(String(64))
    meta: Mapped[dict | None] = mapped_column("metadata", JSONColumn)
