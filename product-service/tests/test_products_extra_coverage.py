import uuid

import pytest
from httpx import AsyncClient

from tests.helpers import create_category, create_product

pytestmark = pytest.mark.asyncio


async def test_health_check_reports_ok(client: AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["redis"] == "ok"


async def test_get_product_by_slug(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"], name="Slug Lookup Widget")

    resp = await client.get(f"/products/{product['slug']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == product["id"]


async def test_get_nonexistent_product_returns_404(client: AsyncClient) -> None:
    resp = await client.get(f"/products/{uuid.uuid4()}")
    assert resp.status_code == 404

    resp_slug = await client.get("/products/does-not-exist")
    assert resp_slug.status_code == 404


async def test_list_products_filters_and_pagination(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token, name="Filtered Category")
    await create_product(client, admin_token, category["id"], name="Cheap Item", price="5.00")
    await create_product(client, admin_token, category["id"], name="Expensive Item", price="500.00")

    resp = await client.get(
        "/products",
        params={"category_id": category["id"], "min_price": "1", "max_price": "10", "page": 1, "page_size": 5},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["page"] == 1
    assert body["page_size"] == 5
    names = [item["name"] for item in body["items"]]
    assert "Cheap Item" in names
    assert "Expensive Item" not in names


async def test_create_product_with_unknown_category_returns_404(client: AsyncClient, admin_token: str) -> None:
    resp = await client.post(
        "/products",
        json={
            "name": "Orphan Product",
            "price": "9.99",
            "stock_quantity": 1,
            "category_id": str(uuid.uuid4()),
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 404


async def test_update_nonexistent_product_returns_404(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    resp = await client.put(
        f"/products/{uuid.uuid4()}",
        json={
            "name": "Ghost",
            "price": "1.00",
            "category_id": category["id"],
            "is_active": True,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 404


async def test_update_product_with_unknown_category_returns_404(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"])

    resp = await client.put(
        f"/products/{product['id']}",
        json={
            "name": "Renamed",
            "price": "1.00",
            "category_id": str(uuid.uuid4()),
            "is_active": True,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 404


async def test_stock_adjustment_on_nonexistent_product_returns_404(client: AsyncClient, admin_token: str) -> None:
    resp = await client.patch(
        f"/products/{uuid.uuid4()}/stock",
        json={"delta": 1},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 404


async def test_delete_nonexistent_product_returns_404(client: AsyncClient, admin_token: str) -> None:
    resp = await client.delete(
        f"/products/{uuid.uuid4()}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 404


async def test_customer_cannot_create_category(client: AsyncClient, customer_token: str) -> None:
    resp = await client.post(
        "/categories",
        json={"name": "Blocked"},
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert resp.status_code == 403
