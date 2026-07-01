import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole

pytestmark = pytest.mark.asyncio


async def test_health_check_reports_ok(client: AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["redis"] == "ok"


async def test_login_unknown_email_returns_401(client: AsyncClient, unique_email: str) -> None:
    resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    assert resp.status_code == 401


async def test_login_inactive_user_returns_401(
    client: AsyncClient, unique_email: str, db_session: AsyncSession
) -> None:
    await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    await db_session.execute(update(User).where(User.email == unique_email).values(is_active=False))
    await db_session.commit()

    resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    assert resp.status_code == 401


async def test_refresh_with_garbage_token_returns_401(client: AsyncClient) -> None:
    resp = await client.post("/auth/refresh", json={"refresh_token": "not-a-real-token"})
    assert resp.status_code == 401


async def test_logout_with_garbage_token_returns_401(client: AsyncClient, unique_email: str) -> None:
    await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    login_resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    access_token = login_resp.json()["access_token"]

    resp = await client.post(
        "/auth/logout",
        json={"refresh_token": "not-a-real-token"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert resp.status_code == 401


async def test_super_admin_can_promote_user_role(
    client: AsyncClient, unique_email: str, db_session: AsyncSession
) -> None:
    await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    await db_session.execute(update(User).where(User.email == unique_email).values(role=UserRole.SUPER_ADMIN))
    await db_session.commit()

    login_resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    super_admin_token = login_resp.json()["access_token"]

    me_resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {super_admin_token}"})
    user_id = me_resp.json()["id"]

    resp = await client.patch(
        f"/auth/users/{user_id}/role",
        json={"role": "admin"},
        headers={"Authorization": f"Bearer {super_admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["role"] == "admin"
