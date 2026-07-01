import pytest
from httpx import AsyncClient

from tests.helpers import create_category, create_product

pytestmark = pytest.mark.asyncio


async def test_soft_deleted_product_hidden_from_public_list_but_visible_to_admin(
    client: AsyncClient, admin_token: str
) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"])

    delete_resp = await client.delete(
        f"/products/{product['id']}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert delete_resp.status_code == 204

    public_list_resp = await client.get("/products")
    public_ids = [item["id"] for item in public_list_resp.json()["items"]]
    assert product["id"] not in public_ids

    admin_list_resp = await client.get(
        "/products",
        params={"include_inactive": "true"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    admin_ids = [item["id"] for item in admin_list_resp.json()["items"]]
    assert product["id"] in admin_ids


async def test_include_inactive_requires_admin(client: AsyncClient, customer_token: str) -> None:
    resp = await client.get(
        "/products",
        params={"include_inactive": "true"},
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert resp.status_code == 403
