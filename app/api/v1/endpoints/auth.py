"""Authentication and farmer-profile endpoints."""
from fastapi import APIRouter, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import NotFoundError
from app.core.security import decode_token
from app.schemas.common import Message
from app.schemas.user import (
    AlertPreferenceOut,
    AlertPreferenceUpdate,
    AuthResponse,
    LoginRequest,
    PasswordChangeRequest,
    ProfilePhotoOut,
    RefreshRequest,
    RegisterRequest,
    TokenPair,
    UserOut,
    UserUpdate,
)
from app.services import user_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a farmer account",
)
async def register(payload: RegisterRequest, db: DbSession) -> AuthResponse:
    user = await user_service.register(db, payload)
    return AuthResponse(
        user=UserOut.model_validate(user), tokens=user_service.issue_tokens(user)
    )


@router.post("/login", response_model=AuthResponse, summary="Log in")
async def login(payload: LoginRequest, db: DbSession) -> AuthResponse:
    user = await user_service.authenticate(db, payload)
    return AuthResponse(
        user=UserOut.model_validate(user), tokens=user_service.issue_tokens(user)
    )


@router.post("/refresh", response_model=TokenPair, summary="Exchange a refresh token")
async def refresh(payload: RefreshRequest, db: DbSession) -> TokenPair:
    claims = decode_token(payload.refresh_token, expected_type="refresh")
    user = await user_service.get_by_id(db, int(claims["sub"]))
    return user_service.issue_tokens(user)


@router.get("/me", response_model=UserOut, summary="Current farmer profile")
async def read_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch(
    "/me",
    response_model=UserOut,
    summary="Update farmer profile (partial)",
    description=(
        "Send only the fields that change. Field names are snake_case, "
        "`date_of_birth` is YYYY-MM-DD and `cnic` is 13 digits with no dashes. "
        "Password changes use POST /auth/change-password instead."
    ),
)
async def update_me(payload: UserUpdate, user: CurrentUser, db: DbSession) -> UserOut:
    updated = await user_service.update_profile(db, user, payload)
    return UserOut.model_validate(updated)


@router.get(
    "/me/photo",
    response_model=ProfilePhotoOut,
    summary="Fetch the stored profile photo as base64",
)
async def read_photo(user: CurrentUser) -> ProfilePhotoOut:
    if not user.profile_picture:
        raise NotFoundError("No profile photo set.")
    return ProfilePhotoOut(profile_photo_base64=user.profile_picture)


@router.delete(
    "/me/photo",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove the profile photo",
)
async def delete_photo(user: CurrentUser, db: DbSession) -> Response:
    user.profile_picture = None
    await db.flush()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/change-password", response_model=Message, summary="Change account password"
)
async def change_password(
    payload: PasswordChangeRequest, user: CurrentUser, db: DbSession
) -> Message:
    await user_service.change_password(
        db, user, payload.current_password, payload.new_password
    )
    return Message(message="Password updated.")


@router.get(
    "/me/alert-preferences",
    response_model=AlertPreferenceOut,
    summary="Read alert preferences",
)
async def read_preferences(user: CurrentUser, db: DbSession) -> AlertPreferenceOut:
    prefs = await user_service.get_or_create_preferences(db, user.id)
    return AlertPreferenceOut.model_validate(prefs)


@router.patch(
    "/me/alert-preferences",
    response_model=AlertPreferenceOut,
    summary="Update alert preferences",
)
async def update_preferences(
    payload: AlertPreferenceUpdate, user: CurrentUser, db: DbSession
) -> AlertPreferenceOut:
    prefs = await user_service.update_preferences(db, user.id, payload)
    return AlertPreferenceOut.model_validate(prefs)
