import pytest
from httpx import AsyncClient

from tests.helpers import create_category

pytestmark = pytest.mark.asyncio


async def test_unauthenticated_post_product_returns_401(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    resp = await client.post(
        "/products",
        json={
            "name": "Widget",
            "price": "9.99",
            "stock_quantity": 1,
            "category_id": category["id"],
        },
    )
    assert resp.status_code == 401


async def test_customer_post_product_returns_403(
    client: AsyncClient, admin_token: str, customer_token: str
) -> None:
    category = await create_category(client, admin_token)
    resp = await client.post(
        "/products",
        json={
            "name": "Widget",
            "price": "9.99",
            "stock_quantity": 1,
            "category_id": category["id"],
        },
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert resp.status_code == 403
