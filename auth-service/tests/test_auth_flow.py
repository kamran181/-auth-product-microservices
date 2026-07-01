import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _register_and_login(client: AsyncClient, email: str) -> dict:
    register_resp = await client.post(
        "/auth/register",
        json={"email": email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    assert register_resp.status_code == 201

    login_resp = await client.post("/auth/login", json={"email": email, "password": "SuperSecret1"})
    assert login_resp.status_code == 200
    return login_resp.json()


async def test_register_login_access_logout_then_token_rejected(client: AsyncClient, unique_email: str) -> None:
    tokens = await _register_and_login(client, unique_email)
    access_token = tokens["access_token"]

    me_resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == unique_email

    logout_resp = await client.post(
        "/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert logout_resp.status_code == 204

    refresh_resp = await client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refresh_resp.status_code == 401


async def test_register_duplicate_email_returns_conflict(client: AsyncClient, unique_email: str) -> None:
    await _register_and_login(client, unique_email)
    dup_resp = await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    assert dup_resp.status_code == 409


async def test_register_weak_password_returns_422(client: AsyncClient, unique_email: str) -> None:
    resp = await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "weak", "full_name": "Test User"},
    )
    assert resp.status_code == 422


async def test_register_password_missing_uppercase_and_digit_returns_422(
    client: AsyncClient, unique_email: str
) -> None:
    # Regression: this used to 500 instead of 422 (unserializable ValueError in ctx).
    resp = await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "stringst", "full_name": "Test User"},
    )
    assert resp.status_code == 422


async def test_patch_me_updates_full_name(client: AsyncClient, unique_email: str) -> None:
    tokens = await _register_and_login(client, unique_email)
    resp = await client.patch(
        "/auth/me",
        json={"full_name": "New Name"},
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "New Name"


async def test_me_without_token_returns_401(client: AsyncClient) -> None:
    resp = await client.get("/auth/me")
    assert resp.status_code == 401
