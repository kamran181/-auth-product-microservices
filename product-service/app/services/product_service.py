import uuid
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate
from app.services.category_service import get_category_by_id
from app.services.slug_service import generate_unique_slug


async def create_product(db: AsyncSession, payload: ProductCreate, created_by: uuid.UUID) -> Product:
    category = await get_category_by_id(db, payload.category_id)
    if category is None:
        raise NotFoundException("Category does not exist")

    slug = await generate_unique_slug(db, Product, payload.name)

    product = Product(
        name=payload.name,
        slug=slug,
        description=payload.description,
        price=payload.price,
        stock_quantity=payload.stock_quantity,
        category_id=payload.category_id,
        created_by=created_by,
    )
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


async def get_product_by_id(db: AsyncSession, product_id: uuid.UUID) -> Product | None:
    result = await db.execute(select(Product).where(Product.id == product_id))
    return result.scalar_one_or_none()


async def get_product_by_slug(db: AsyncSession, slug: str) -> Product | None:
    result = await db.execute(select(Product).where(Product.slug == slug))
    return result.scalar_one_or_none()


async def get_product_by_id_or_slug(db: AsyncSession, identifier: str) -> Product | None:
    try:
        product_id = uuid.UUID(identifier)
    except ValueError:
        return await get_product_by_slug(db, identifier)
    return await get_product_by_id(db, product_id)


async def list_products(
    db: AsyncSession,
    *,
    page: int,
    page_size: int,
    category_id: uuid.UUID | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    include_inactive: bool = False,
) -> tuple[list[Product], int]:
    filters = []
    if not include_inactive:
        filters.append(Product.is_active.is_(True))
    if category_id is not None:
        filters.append(Product.category_id == category_id)
    if min_price is not None:
        filters.append(Product.price >= min_price)
    if max_price is not None:
        filters.append(Product.price <= max_price)

    count_query = select(func.count()).select_from(Product)
    list_query = select(Product).order_by(Product.created_at.desc())
    for condition in filters:
        count_query = count_query.where(condition)
        list_query = list_query.where(condition)

    total_result = await db.execute(count_query)
    total_count = total_result.scalar_one()

    list_query = list_query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(list_query)
    items = list(result.scalars().all())

    return items, total_count


async def update_product(db: AsyncSession, product: Product, payload: ProductUpdate) -> Product:
    category = await get_category_by_id(db, payload.category_id)
    if category is None:
        raise NotFoundException("Category does not exist")

    product.name = payload.name
    product.description = payload.description
    product.price = payload.price
    product.category_id = payload.category_id
    product.is_active = payload.is_active
    await db.commit()
    await db.refresh(product)
    return product


async def adjust_stock(db: AsyncSession, product_id: uuid.UUID, delta: int) -> Product:
    """Atomically adjust stock_quantity with a DB-level guard against negative stock.

    Uses a single UPDATE ... WHERE stock_quantity + delta >= 0 statement so concurrent
    decrements are serialized by the database rather than racing on a read-modify-write.
    """
    result = await db.execute(
        update(Product)
        .where(Product.id == product_id, Product.stock_quantity + delta >= 0)
        .values(stock_quantity=Product.stock_quantity + delta)
        .returning(Product)
    )
    updated_product = result.scalar_one_or_none()
    await db.commit()

    if updated_product is not None:
        return updated_product

    product = await get_product_by_id(db, product_id)
    if product is None:
        raise NotFoundException("Product not found")
    raise BadRequestException(
        f"Stock adjustment of {delta} would bring stock_quantity below 0 (current: {product.stock_quantity})"
    )


async def soft_delete_product(db: AsyncSession, product: Product) -> Product:
    product.is_active = False
    await db.commit()
    await db.refresh(product)
    return product
