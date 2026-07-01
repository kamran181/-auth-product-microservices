from datetime import datetime, timezone

from redis.asyncio import Redis

BLACKLIST_KEY = "blacklist:{jti}"


async def blacklist_token(redis: Redis, jti: str, expires_at: datetime) -> None:
    ttl_seconds = int((expires_at - datetime.now(timezone.utc)).total_seconds())
    if ttl_seconds <= 0:
        return
    await redis.set(BLACKLIST_KEY.format(jti=jti), "1", ex=ttl_seconds)


async def is_token_blacklisted(redis: Redis, jti: str) -> bool:
    return await redis.exists(BLACKLIST_KEY.format(jti=jti)) == 1
