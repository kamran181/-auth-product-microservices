import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_sixth_failed_login_returns_429(client: AsyncClient, unique_email: str) -> None:
    await client.post(
        "/auth/register",
        json={"email": unique_email, "password": "SuperSecret1", "full_name": "Test User"},
    )

    for _ in range(5):
        resp = await client.post("/auth/login", json={"email": unique_email, "password": "WrongPassword1"})
        assert resp.status_code == 401

    sixth_resp = await client.post("/auth/login", json={"email": unique_email, "password": "WrongPassword1"})
    assert sixth_resp.status_code == 429

    correct_password_resp = await client.post(
        "/auth/login", json={"email": unique_email, "password": "SuperSecret1"}
    )
    assert correct_password_resp.status_code == 429
