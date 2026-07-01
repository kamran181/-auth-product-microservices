from httpx import AsyncClient


async def create_category(client: AsyncClient, admin_token: str, name: str = "Electronics") -> dict:
    resp = await client.post(
        "/categories",
        json={"name": name},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


async def create_product(
    client: AsyncClient,
    admin_token: str,
    category_id: str,
    *,
    name: str = "Widget",
    price: str = "19.99",
    stock_quantity: int = 10,
) -> dict:
    resp = await client.post(
        "/products",
        json={
            "name": name,
            "description": "A test widget",
            "price": price,
            "stock_quantity": stock_quantity,
            "category_id": category_id,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()
