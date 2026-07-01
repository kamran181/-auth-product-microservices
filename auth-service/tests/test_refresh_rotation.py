import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_refresh_rotates_token_and_rejects_old_one(client: AsyncClient, unique_email: str) -> None:
    await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    login_resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    old_tokens = login_resp.json()

    refresh_resp = await client.post("/auth/refresh", json={"refresh_token": old_tokens["refresh_token"]})
    assert refresh_resp.status_code == 200
    new_tokens = refresh_resp.json()
    assert new_tokens["refresh_token"] != old_tokens["refresh_token"]

    reuse_resp = await client.post("/auth/refresh", json={"refresh_token": old_tokens["refresh_token"]})
    assert reuse_resp.status_code == 401

    second_refresh_resp = await client.post("/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]})
    assert second_refresh_resp.status_code == 200
