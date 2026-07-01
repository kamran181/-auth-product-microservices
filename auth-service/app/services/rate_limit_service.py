from redis.asyncio import Redis

from app.core.config import settings

LOGIN_ATTEMPTS_KEY = "login_attempts:{email}"


async def record_failed_login(redis: Redis, email: str) -> int:
    key = LOGIN_ATTEMPTS_KEY.format(email=email)
    attempts = await redis.incr(key)
    if attempts == 1:
        await redis.expire(key, settings.RATE_LIMIT_WINDOW_MINUTES * 60)
    return attempts


async def is_login_rate_limited(redis: Redis, email: str) -> bool:
    key = LOGIN_ATTEMPTS_KEY.format(email=email)
    attempts = await redis.get(key)
    if attempts is None:
        return False
    return int(attempts) >= settings.RATE_LIMIT_MAX_ATTEMPTS


async def reset_login_attempts(redis: Redis, email: str) -> None:
    key = LOGIN_ATTEMPTS_KEY.format(email=email)
    await redis.delete(key)
