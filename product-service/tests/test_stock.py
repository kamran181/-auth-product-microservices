import asyncio

import pytest
from httpx import AsyncClient

from tests.helpers import create_category, create_product

pytestmark = pytest.mark.asyncio


async def test_valid_stock_reduction(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"], stock_quantity=10)

    resp = await client.patch(
        f"/products/{product['id']}/stock",
        json={"delta": -3},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["stock_quantity"] == 7


async def test_stock_delta_below_zero_returns_400(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"], stock_quantity=5)

    resp = await client.patch(
        f"/products/{product['id']}/stock",
        json={"delta": -10},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 400

    unchanged_resp = await client.get(f"/products/{product['id']}")
    assert unchanged_resp.json()["stock_quantity"] == 5


async def test_concurrent_decrements_never_go_negative(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    product = await create_product(client, admin_token, category["id"], stock_quantity=10)

    async def decrement() -> int:
        resp = await client.patch(
            f"/products/{product['id']}/stock",
            json={"delta": -3},
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        return resp.status_code

    results = await asyncio.gather(*(decrement() for _ in range(5)))

    final_resp = await client.get(f"/products/{product['id']}")
    final_quantity = final_resp.json()["stock_quantity"]

    assert final_quantity >= 0
    successful = sum(1 for status_code in results if status_code == 200)
    rejected = sum(1 for status_code in results if status_code == 400)
    assert successful + rejected == 5
    assert final_quantity == 10 - successful * 3
