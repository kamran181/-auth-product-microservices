import pytest
from httpx import AsyncClient

from tests.helpers import create_category, create_product

pytestmark = pytest.mark.asyncio


async def test_create_then_get_is_cache_miss_then_hit(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"])

    miss_resp = await client.get(f"/products/{product['id']}")
    assert miss_resp.status_code == 200
    assert miss_resp.headers["X-Cache"] == "MISS"

    hit_resp = await client.get(f"/products/{product['id']}")
    assert hit_resp.status_code == 200
    assert hit_resp.headers["X-Cache"] == "HIT"
    assert hit_resp.json()["id"] == product["id"]


async def test_update_invalidates_cache(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"])

    await client.get(f"/products/{product['id']}")  # warm the cache

    update_resp = await client.put(
        f"/products/{product['id']}",
        json={
            "name": "Updated Widget",
            "description": "Updated description",
            "price": "29.99",
            "category_id": category["id"],
            "is_active": True,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert update_resp.status_code == 200

    next_get_resp = await client.get(f"/products/{product['id']}")
    assert next_get_resp.headers["X-Cache"] == "MISS"
    assert next_get_resp.json()["name"] == "Updated Widget"
