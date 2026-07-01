import uuid
from datetime import datetime, timezone

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, RateLimitException, UnauthorizedException
from app.core.security import (
    TokenType,
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.schemas.token import TokenPair
from app.schemas.user import UserRegister
from app.services.rate_limit_service import is_login_rate_limited, record_failed_login, reset_login_attempts
from app.services.token_service import blacklist_token, is_token_blacklisted
from app.services.user_service import get_user_by_email, get_user_by_id, touch_last_login


async def register_user(db: AsyncSession, payload: UserRegister) -> User:
    existing = await get_user_by_email(db, payload.email)
    if existing is not None:
        raise ConflictException("A user with this email already exists")

    user = User(
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def _issue_token_pair(user: User) -> TokenPair:
    access_token, _ = create_access_token(user_id=user.id, email=user.email, role=user.role.value)
    refresh_token, _jti, _exp = create_refresh_token(user_id=user.id, email=user.email, role=user.role.value)
    return TokenPair(access_token=access_token, refresh_token=refresh_token)


async def login_user(db: AsyncSession, redis: Redis, email: str, password: str) -> TokenPair:
    email = email.lower()

    if await is_login_rate_limited(redis, email):
        raise RateLimitException("Too many failed login attempts. Try again later.")

    user = await get_user_by_email(db, email)
    if user is None or not verify_password(password, user.hashed_password):
        await record_failed_login(redis, email)
        raise UnauthorizedException("Invalid email or password")

    if not user.is_active:
        raise UnauthorizedException("Invalid email or password")

    await reset_login_attempts(redis, email)
    await touch_last_login(db, user)

    return await _issue_token_pair(user)


async def refresh_tokens(db: AsyncSession, redis: Redis, refresh_token: str) -> TokenPair:
    try:
        payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
    except TokenValidationError as exc:
        raise UnauthorizedException("Invalid or expired refresh token") from exc

    jti = payload["jti"]
    if await is_token_blacklisted(redis, jti):
        raise UnauthorizedException("Refresh token has already been used or revoked")

    user = await get_user_by_id(db, uuid.UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise UnauthorizedException("Invalid or expired refresh token")

    exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    await blacklist_token(redis, jti, exp)

    return await _issue_token_pair(user)


async def logout_user(redis: Redis, refresh_token: str) -> None:
    try:
        payload = decode_token(refresh_token, expected_type=TokenType.REFRESH)
    except TokenValidationError as exc:
        raise UnauthorizedException("Invalid or expired refresh token") from exc

    jti = payload["jti"]
    exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    await blacklist_token(redis, jti, exp)
