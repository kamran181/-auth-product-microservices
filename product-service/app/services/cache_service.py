import json
import uuid

from redis.asyncio import Redis

from app.core.config import settings

PRODUCT_CACHE_KEY = "product:{product_id}"


async def get_cached_product(redis: Redis, product_id: uuid.UUID) -> dict | None:
    raw = await redis.get(PRODUCT_CACHE_KEY.format(product_id=product_id))
    if raw is None:
        return None
    return json.loads(raw)


async def set_cached_product(redis: Redis, product_id: uuid.UUID, payload: dict) -> None:
    await redis.set(
        PRODUCT_CACHE_KEY.format(product_id=product_id),
        json.dumps(payload),
        ex=settings.PRODUCT_CACHE_TTL_SECONDS,
    )


async def invalidate_product_cache(redis: Redis, product_id: uuid.UUID) -> None:
    await redis.delete(PRODUCT_CACHE_KEY.format(product_id=product_id))
