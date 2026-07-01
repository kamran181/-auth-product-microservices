import uuid
from decimal import Decimal

from fastapi import APIRouter, Depends, Response, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, NotFoundException
from app.core.roles import UserRole, role_at_least
from app.dependencies.auth import get_optional_auth_context, require_role
from app.dependencies.db import get_db
from app.dependencies.pagination import PaginationParams, pagination_params
from app.dependencies.redis import get_redis
from app.schemas.auth_context import AuthContext
from app.schemas.product import ProductCreate, ProductListResponse, ProductResponse, ProductUpdate, StockAdjustment
from app.services.cache_service import get_cached_product, invalidate_product_cache, set_cached_product
from app.services.product_service import (
    adjust_stock,
    create_product,
    get_product_by_id_or_slug,
    list_products,
    soft_delete_product,
    update_product,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=ProductListResponse)
async def get_products(
    category_id: uuid.UUID | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    include_inactive: bool = False,
    pagination: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext | None = Depends(get_optional_auth_context),
) -> ProductListResponse:
    if include_inactive:
        if auth_context is None or not role_at_least(auth_context.role, UserRole.ADMIN):
            raise ForbiddenException("Only admins may view inactive products")

    items, total_count = await list_products(
        db,
        page=pagination.page,
        page_size=pagination.page_size,
        category_id=category_id,
        min_price=min_price,
        max_price=max_price,
        include_inactive=include_inactive,
    )
    return ProductListResponse(
        total_count=total_count,
        page=pagination.page,
        page_size=pagination.page_size,
        items=[ProductResponse.model_validate(item) for item in items],
    )


@router.get("/{identifier}", response_model=ProductResponse)
async def get_product(
    identifier: str,
    response: Response,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> ProductResponse:
    try:
        product_id = uuid.UUID(identifier)
    except ValueError:
        product_id = None

    if product_id is not None:
        cached = await get_cached_product(redis, product_id)
        if cached is not None:
            response.headers["X-Cache"] = "HIT"
            return ProductResponse.model_validate(cached)

    product = await get_product_by_id_or_slug(db, identifier)
    if product is None or not product.is_active:
        raise NotFoundException("Product not found")

    product_response = ProductResponse.model_validate(product)
    await set_cached_product(redis, product.id, product_response.model_dump(mode="json"))
    response.headers["X-Cache"] = "MISS"
    return product_response


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def post_product(
    payload: ProductCreate,
    db: AsyncSession = Depends(get_db),
    auth_context: AuthContext = Depends(require_role(UserRole.ADMIN)),
) -> ProductResponse:
    product = await create_product(db, payload, created_by=auth_context.user_id)
    return ProductResponse.model_validate(product)


@router.put("/{product_id}", response_model=ProductResponse)
async def put_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    auth_context: AuthContext = Depends(require_role(UserRole.ADMIN)),
) -> ProductResponse:
    product = await get_product_by_id_or_slug(db, str(product_id))
    if product is None:
        raise NotFoundException("Product not found")

    updated = await update_product(db, product, payload)
    await invalidate_product_cache(redis, product_id)
    return ProductResponse.model_validate(updated)


@router.patch("/{product_id}/stock", response_model=ProductResponse)
async def patch_product_stock(
    product_id: uuid.UUID,
    payload: StockAdjustment,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    auth_context: AuthContext = Depends(require_role(UserRole.ADMIN)),
) -> ProductResponse:
    updated = await adjust_stock(db, product_id, payload.delta)
    await invalidate_product_cache(redis, product_id)
    return ProductResponse.model_validate(updated)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    auth_context: AuthContext = Depends(require_role(UserRole.ADMIN)),
) -> None:
    product = await get_product_by_id_or_slug(db, str(product_id))
    if product is None:
        raise NotFoundException("Product not found")

    await soft_delete_product(db, product)
    await invalidate_product_cache(redis, product_id)
