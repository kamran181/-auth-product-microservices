import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole

pytestmark = pytest.mark.asyncio


async def _register_login(client: AsyncClient, email: str) -> dict:
    await client.post(
        "/auth/register",
        json={"email": email, "password": "SuperSecret1", "full_name": "Test User"},
    )
    resp = await client.post("/auth/login", json={"email": email, "password": "SuperSecret1"})
    return resp.json()


async def test_customer_cannot_access_admin_endpoint(client: AsyncClient, unique_email: str) -> None:
    tokens = await _register_login(client, unique_email)
    resp = await client.get(
        "/auth/users",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert resp.status_code == 403


async def test_admin_can_list_users(client: AsyncClient, unique_email: str, db_session: AsyncSession) -> None:
    tokens = await _register_login(client, unique_email)
    await db_session.execute(update(User).where(User.email == unique_email).values(role=UserRole.ADMIN))
    await db_session.commit()

    login_resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    admin_tokens = login_resp.json()

    resp = await client.get(
        "/auth/users",
        headers={"Authorization": f"Bearer {admin_tokens['access_token']}"},
    )
    assert resp.status_code == 200
    assert "total_count" in resp.json()


async def test_admin_cannot_change_role_requires_super_admin(
    client: AsyncClient, unique_email: str, db_session: AsyncSession
) -> None:
    tokens = await _register_login(client, unique_email)
    await db_session.execute(update(User).where(User.email == unique_email).values(role=UserRole.ADMIN))
    await db_session.commit()

    login_resp = await client.post("/auth/login", json={"email": unique_email, "password": "SuperSecret1"})
    admin_tokens = login_resp.json()

    me_resp = await client.get("/auth/me", headers={"Authorization": f"Bearer {admin_tokens['access_token']}"})
    user_id = me_resp.json()["id"]

    resp = await client.patch(
        f"/auth/users/{user_id}/role",
        json={"role": "admin"},
        headers={"Authorization": f"Bearer {admin_tokens['access_token']}"},
    )
    assert resp.status_code == 403
