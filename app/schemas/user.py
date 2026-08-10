"""User / profile schemas."""
import base64
import binascii
import re
from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.config import settings
from app.schemas.common import ORMModel

CNIC_RE = re.compile(r"^\d{13}$")
MOBILE_RE = re.compile(r"^03\d{9}$")

Gender = Literal["Male", "Female", "Other"]


def normalize_mobile(value: str) -> str:
    """Accept 03331665911 / 0333-1665911 / +923331665911 -> 03331665911."""
    digits = re.sub(r"[^\d+]", "", value)
    if digits.startswith("+92"):
        digits = "0" + digits[3:]
    elif digits.startswith("92") and len(digits) == 12:
        digits = "0" + digits[2:]
    if not MOBILE_RE.match(digits):
        raise ValueError("mobile must be a valid Pakistani number, e.g. 03331665911")
    return digits


def validate_base64_photo(value: str) -> str:
    payload = value.split(",", 1)[-1].strip()  # tolerate data: URI prefixes
    try:
        raw = base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("profile_photo_base64 is not valid base64") from exc
    if len(raw) > settings.MAX_PHOTO_BYTES:
        raise ValueError(
            f"photo exceeds {settings.MAX_PHOTO_BYTES // (1024 * 1024)} MB limit"
        )
    return payload


class ProfileFields(BaseModel):
    """Fields a farmer may set on their own profile."""

    full_name: Annotated[str, Field(min_length=2, max_length=255)] | None = None
    cnic: str | None = None
    gender: Gender | None = None
    date_of_birth: date | None = None
    province: Annotated[str, Field(max_length=100)] | None = None
    district: Annotated[str, Field(max_length=100)] | None = None
    tehsil: Annotated[str, Field(max_length=100)] | None = None
    village: Annotated[str, Field(max_length=100)] | None = None
    permanent_address: Annotated[str, Field(max_length=1000)] | None = None

    @field_validator("cnic")
    @classmethod
    def _cnic(cls, v: str | None) -> str | None:
        if v is None:
            return v
        digits = re.sub(r"\D", "", v)
        if not CNIC_RE.match(digits):
            raise ValueError("cnic must be 13 digits with no dashes")
        return digits

    @field_validator("date_of_birth")
    @classmethod
    def _dob(cls, v: date | None) -> date | None:
        if v and v >= date.today():
            raise ValueError("date_of_birth must be in the past")
        return v


class UserUpdate(ProfileFields):
    """PATCH /auth/me — every field optional; only sent fields are applied."""

    profile_photo_base64: str | None = None

    @field_validator("profile_photo_base64")
    @classmethod
    def _photo(cls, v: str | None) -> str | None:
        return validate_base64_photo(v) if v else v


class UserOut(ORMModel):
    id: int
    full_name: str
    email: str
    mobile: str | None = None
    role: str | None = None
    created_at: datetime | None = None
    cnic: str | None = None
    gender: str | None = None
    date_of_birth: date | None = None
    province: str | None = None
    district: str | None = None
    tehsil: str | None = None
    village: str | None = None
    permanent_address: str | None = None
    has_profile_photo: bool = False


class ProfilePhotoOut(BaseModel):
    profile_photo_base64: str | None = None


class RegisterRequest(ProfileFields):
    mobile: str
    password: Annotated[str, Field(min_length=8, max_length=128)]
    full_name: Annotated[str, Field(min_length=2, max_length=255)]
    email: EmailStr | None = None

    @field_validator("mobile")
    @classmethod
    def _mobile(cls, v: str) -> str:
        return normalize_mobile(v)


class LoginRequest(BaseModel):
    """Login with either a mobile number or an email address."""

    identifier: str = Field(
        ..., description="Mobile number (03xxxxxxxxx) or email address"
    )
    password: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: Annotated[str, Field(min_length=8, max_length=128)]


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str


class AuthResponse(BaseModel):
    user: UserOut
    tokens: TokenPair


class AlertPreferenceUpdate(BaseModel):
    email_alerts: bool | None = None
    sms_alerts: bool | None = None
    phone_number: str | None = None
    alert_frequency: Literal["instant", "daily", "weekly"] | None = None
    alert_types: list[str] | None = None


class AlertPreferenceOut(ORMModel):
    id: int
    user_id: int | None = None
    email_alerts: bool | None = None
    sms_alerts: bool | None = None
    phone_number: str | None = None
    alert_frequency: str | None = None
    alert_types: list[str] | None = None
    last_sent: datetime | None = None
