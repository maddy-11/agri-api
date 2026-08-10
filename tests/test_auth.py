import base64

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_derives_email_from_mobile(registered: dict):
    assert registered["user"]["email"] == "03331665911@mobile.kehsan.pk"
    assert registered["user"]["mobile"] == "03331665911"
    assert registered["user"]["role"] == "farmer"
    assert registered["tokens"]["access_token"]


async def test_duplicate_registration_conflicts(client: AsyncClient, registered):
    resp = await client.post(
        "/auth/register",
        json={
            "mobile": "0333-1665911",
            "password": "StrongPass123",
            "full_name": "Someone Else",
        },
    )
    assert resp.status_code == 409


async def test_login_with_mobile_and_with_email(client: AsyncClient, registered):
    for identifier in ("03331665911", "03331665911@mobile.kehsan.pk"):
        resp = await client.post(
            "/auth/login", json={"identifier": identifier, "password": "StrongPass123"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["tokens"]["access_token"]


async def test_login_with_wrong_password_is_401(client: AsyncClient, registered):
    resp = await client.post(
        "/auth/login", json={"identifier": "03331665911", "password": "nope"}
    )
    assert resp.status_code == 401


async def test_me_requires_a_token(client: AsyncClient):
    assert (await client.get("/auth/me")).status_code == 401


async def test_patch_me_is_partial(client: AsyncClient, auth_headers):
    resp = await client.patch(
        "/auth/me",
        headers=auth_headers,
        json={
            "cnic": "3520212345671",
            "gender": "Male",
            "date_of_birth": "1990-01-15",
            "district": "Chakwal",
        },
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["cnic"] == "3520212345671"
    assert body["district"] == "Chakwal"
    assert body["full_name"] == "Ali Khan"  # untouched by the partial update
    assert body["has_profile_photo"] is False
    assert "profile_photo_url" not in body

    # A second patch must not clear fields that were omitted.
    resp = await client.patch(
        "/auth/me", headers=auth_headers, json={"village": "Taja"}
    )
    assert resp.json()["district"] == "Chakwal"
    assert resp.json()["village"] == "Taja"


async def test_patch_me_photo_sets_has_profile_photo(client: AsyncClient, auth_headers):
    photo = base64.b64encode(b"fake-jpeg-bytes").decode()
    resp = await client.patch(
        "/auth/me", headers=auth_headers, json={"profile_photo_base64": photo}
    )
    assert resp.status_code == 200
    assert resp.json()["has_profile_photo"] is True

    fetched = await client.get("/auth/me/photo", headers=auth_headers)
    assert fetched.json()["profile_photo_base64"] == photo


async def test_patch_me_rejects_bad_cnic(client: AsyncClient, auth_headers):
    resp = await client.patch("/auth/me", headers=auth_headers, json={"cnic": "123"})
    assert resp.status_code == 422


async def test_change_password_then_login(client: AsyncClient, auth_headers):
    resp = await client.post(
        "/auth/change-password",
        headers=auth_headers,
        json={"current_password": "StrongPass123", "new_password": "EvenStronger456"},
    )
    assert resp.status_code == 200

    assert (
        await client.post(
            "/auth/login",
            json={"identifier": "03331665911", "password": "StrongPass123"},
        )
    ).status_code == 401
    assert (
        await client.post(
            "/auth/login",
            json={"identifier": "03331665911", "password": "EvenStronger456"},
        )
    ).status_code == 200


async def test_refresh_token_returns_new_pair(client: AsyncClient, registered):
    resp = await client.post(
        "/auth/refresh", json={"refresh_token": registered["tokens"]["refresh_token"]}
    )
    assert resp.status_code == 200
    assert resp.json()["access_token"]


async def test_access_token_rejected_by_refresh_endpoint(
    client: AsyncClient, registered
):
    resp = await client.post(
        "/auth/refresh", json={"refresh_token": registered["tokens"]["access_token"]}
    )
    assert resp.status_code == 401
