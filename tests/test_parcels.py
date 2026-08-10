import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

PARCEL = {
    "name": "North Field",
    "district": "Chakwal",
    "tehsil": "Chakwal Rural",
    "village": "Taja",
    "crop_name": "Wheat",
    "ownership": "Own",
    "parcel_type": "Farm",
    "irrigation_source": "Canal",
    "soil_type": "Loam",
    "issues_notes": "Optional notes",
    "geojson": {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[[72.8, 32.9], [72.9, 32.9], [72.9, 33.0], [72.8, 32.9]]],
        },
    },
    "analysis_data": {"ndvi": 0.62, "crop_status": "Healthy Vegetation"},
}


async def _create(client: AsyncClient, headers: dict) -> dict:
    resp = await client.post("/farmer_parcels", headers=headers, json=PARCEL)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_create_and_list(client: AsyncClient, auth_headers):
    created = await _create(client, auth_headers)
    assert created["name"] == "North Field"
    assert created["analysis_data"]["ndvi"] == 0.62

    listed = await client.get("/farmer_parcels", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["total"] == 1


async def test_put_replaces_the_parcel(client: AsyncClient, auth_headers):
    created = await _create(client, auth_headers)
    body = {**PARCEL, "name": "South Field", "crop_name": "Maize"}
    body.pop("issues_notes")

    resp = await client.put(
        f"/farmer_parcels/{created['id']}", headers=auth_headers, json=body
    )
    assert resp.status_code == 200, resp.text
    updated = resp.json()
    assert updated["id"] == created["id"]
    assert updated["name"] == "South Field"
    assert updated["crop_name"] == "Maize"
    # PUT is a full replace: an omitted optional field is cleared.
    assert updated["issues_notes"] is None


async def test_put_unknown_parcel_is_404(client: AsyncClient, auth_headers):
    resp = await client.put(
        "/farmer_parcels/999999", headers=auth_headers, json=PARCEL
    )
    assert resp.status_code == 404


async def test_parcel_of_another_user_is_404(client: AsyncClient, auth_headers):
    created = await _create(client, auth_headers)

    other = await client.post(
        "/auth/register",
        json={
            "mobile": "03009998877",
            "password": "OtherPass123",
            "full_name": "Other Farmer",
        },
    )
    other_headers = {
        "Authorization": f"Bearer {other.json()['tokens']['access_token']}"
    }

    assert (
        await client.get(f"/farmer_parcels/{created['id']}", headers=other_headers)
    ).status_code == 404
    assert (
        await client.put(
            f"/farmer_parcels/{created['id']}", headers=other_headers, json=PARCEL
        )
    ).status_code == 404


async def test_hide_removes_parcel_from_the_default_list(
    client: AsyncClient, auth_headers
):
    created = await _create(client, auth_headers)

    hidden = await client.patch(
        f"/farmer_parcels/{created['id']}/hide", headers=auth_headers
    )
    assert hidden.status_code == 200
    assert hidden.json()["is_hidden"] is True

    listed = await client.get("/farmer_parcels", headers=auth_headers)
    assert listed.json()["total"] == 0

    with_hidden = await client.get(
        "/farmer_parcels?include_hidden=true", headers=auth_headers
    )
    assert with_hidden.json()["total"] == 1


async def test_invalid_geojson_is_rejected(client: AsyncClient, auth_headers):
    resp = await client.post(
        "/farmer_parcels",
        headers=auth_headers,
        json={**PARCEL, "geojson": {"type": "Nonsense"}},
    )
    assert resp.status_code == 422


async def test_costs_summary(client: AsyncClient, auth_headers):
    parcel = await _create(client, auth_headers)
    pid = parcel["id"]

    for payload in (
        {"cost_type": "seed", "quantity": 10, "unit_price": 250},
        {"cost_type": "fertilizer", "total_cost": 4000},
    ):
        resp = await client.post(
            f"/farmer_parcels/{pid}/costs", headers=auth_headers, json=payload
        )
        assert resp.status_code == 201, resp.text

    summary = await client.get(
        f"/farmer_parcels/{pid}/costs/summary", headers=auth_headers
    )
    assert summary.status_code == 200
    body = summary.json()
    assert float(body["total"]) == 6500.0
    assert float(body["by_type"]["seed"]) == 2500.0


async def test_health_endpoints(client: AsyncClient):
    assert (await client.get("/health")).status_code == 200
    assert (await client.get("/")).json()["status"] == "ok"
