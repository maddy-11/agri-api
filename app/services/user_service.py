"""User registration, authentication and profile updates."""
import logging
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    AuthenticationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models import SmsVerification, User, UserAlertPreference
from app.schemas.user import (
    AlertPreferenceUpdate,
    LoginRequest,
    RegisterRequest,
    TokenPair,
    UserUpdate,
    normalize_mobile,
)

logger = logging.getLogger(__name__)


def mobile_to_email(mobile: str) -> str:
    return f"{mobile}@{settings.MOBILE_EMAIL_DOMAIN}"


def issue_tokens(user: User) -> TokenPair:
    return TokenPair(
        access_token=create_access_token(user.id),
        refresh_token=create_refresh_token(user.id),
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def get_by_id(db: AsyncSession, user_id: int) -> User:
    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise NotFoundError("User not found.")
    return user


async def _email_taken(db: AsyncSession, email: str) -> bool:
    return bool(
        await db.scalar(select(User.id).where(func.lower(User.email) == email.lower()))
    )


async def register(db: AsyncSession, payload: RegisterRequest) -> User:
    email = (payload.email or mobile_to_email(payload.mobile)).lower()

    if await _email_taken(db, email):
        raise ConflictError("An account with this mobile number already exists.")
    if await db.scalar(select(User.id).where(User.phone_number == payload.mobile)):
        raise ConflictError("An account with this mobile number already exists.")

    data = payload.model_dump(exclude={"password", "mobile", "email"})
    user = User(
        **data,
        email=email,
        phone_number=payload.mobile,
        password_hash=hash_password(payload.password),
        role="farmer",
        is_verified=False,
    )
    db.add(user)
    await db.flush()

    db.add(UserAlertPreference(user_id=user.id))
    await db.flush()
    logger.info("Registered user id=%s", user.id)
    return user


async def authenticate(db: AsyncSession, payload: LoginRequest) -> User:
    identifier = payload.identifier.strip()
    if "@" in identifier:
        stmt = select(User).where(func.lower(User.email) == identifier.lower())
    else:
        try:
            mobile = normalize_mobile(identifier)
        except ValueError as exc:
            raise AuthenticationError("Invalid credentials.") from exc
        stmt = select(User).where(
            (User.phone_number == mobile)
            | (func.lower(User.email) == mobile_to_email(mobile))
        )

    user = await db.scalar(stmt)
    if user is None or not verify_password(payload.password, user.password_hash):
        # Same message either way — do not leak which accounts exist.
        raise AuthenticationError("Invalid credentials.")
    return user


async def update_profile(db: AsyncSession, user: User, payload: UserUpdate) -> User:
    """Partial update — only fields present in the request body are applied."""
    data = payload.model_dump(exclude_unset=True)
    photo = data.pop("profile_photo_base64", None)

    for field, value in data.items():
        setattr(user, field, value)
    if photo is not None:
        user.profile_picture = photo or None

    await db.flush()
    await db.refresh(user)
    return user


async def change_password(
    db: AsyncSession, user: User, current_password: str, new_password: str
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise ValidationError("Current password is incorrect.")
    if verify_password(new_password, user.password_hash):
        raise ValidationError("New password must differ from the current password.")
    user.password_hash = hash_password(new_password)
    await db.flush()


async def get_or_create_preferences(
    db: AsyncSession, user_id: int
) -> UserAlertPreference:
    prefs = await db.scalar(
        select(UserAlertPreference).where(UserAlertPreference.user_id == user_id)
    )
    if prefs is None:
        prefs = UserAlertPreference(user_id=user_id)
        db.add(prefs)
        await db.flush()
        await db.refresh(prefs)
    return prefs


async def update_preferences(
    db: AsyncSession, user_id: int, payload: AlertPreferenceUpdate
) -> UserAlertPreference:
    prefs = await get_or_create_preferences(db, user_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(prefs, field, value)
    await db.flush()
    await db.refresh(prefs)
    return prefs


async def issue_otp(db: AsyncSession, user: User) -> SmsVerification:
    """Create a one-time SMS code. Delivery is handled by the SMS gateway."""
    code = f"{secrets.randbelow(1_000_000):06d}"
    record = SmsVerification(
        user_id=user.id,
        phone_number=user.phone_number,
        verification_code=code,
        is_verified=False,
        expires_at=datetime.now(timezone.utc).replace(tzinfo=None)
        + timedelta(minutes=settings.OTP_TTL_MINUTES),
    )
    db.add(record)
    user.verification_code = code
    user.verification_expires = record.expires_at
    await db.flush()
    return record


async def verify_otp(db: AsyncSession, mobile: str, code: str) -> User:
    mobile = normalize_mobile(mobile)
    user = await db.scalar(select(User).where(User.phone_number == mobile))
    if user is None:
        raise NotFoundError("User not found.")

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    record = await db.scalar(
        select(SmsVerification)
        .where(
            SmsVerification.phone_number == mobile,
            SmsVerification.verification_code == code,
            SmsVerification.is_verified.is_(False),
        )
        .order_by(SmsVerification.id.desc())
    )
    if record is None or (record.expires_at and record.expires_at < now):
        raise ValidationError("Verification code is invalid or has expired.")

    record.is_verified = True
    user.is_verified = True
    user.verification_code = None
    user.verification_expires = None
    await db.flush()
    return user
