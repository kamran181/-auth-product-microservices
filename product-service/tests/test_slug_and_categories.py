import pytest
from httpx import AsyncClient

from app.services.slug_service import slugify
from tests.helpers import create_category, create_product


def test_slugify_lowercases_and_hyphenates() -> None:
    assert slugify("Wireless Mouse Pro!") == "wireless-mouse-pro"
    assert slugify("  Extra   Spaces  ") == "extra-spaces"


@pytest.mark.asyncio
async def test_duplicate_product_name_gets_suffixed_slug(client: AsyncClient, admin_token: str) -> None:
    category = await create_category(client, admin_token)
    first = await create_product(client, admin_token, category["id"], name="Same Name")
    second = await create_product(client, admin_token, category["id"], name="Same Name")

    assert first["slug"] == "same-name"
    assert second["slug"] == "same-name-2"


@pytest.mark.asyncio
async def test_category_create_and_list(client: AsyncClient, admin_token: str) -> None:
    await create_category(client, admin_token, name="Books")
    resp = await client.get("/categories")
    assert resp.status_code == 200
    names = [c["name"] for c in resp.json()]
    assert "Books" in names
