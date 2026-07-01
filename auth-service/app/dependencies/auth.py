import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import TokenType, TokenValidationError, decode_token
from app.dependencies.db import get_db
from app.dependencies.redis import get_redis
from app.models.user import User, UserRole, role_at_least
from app.services.token_service import is_token_blacklisted
from app.services.user_service import get_user_by_id

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> User:
    if credentials is None:
        raise UnauthorizedException("Missing bearer token")

    try:
        payload = decode_token(credentials.credentials, expected_type=TokenType.ACCESS)
    except TokenValidationError as exc:
        raise UnauthorizedException("Invalid or expired token") from exc

    jti = payload.get("jti")
    if jti and await is_token_blacklisted(redis, jti):
        raise UnauthorizedException("Token has been revoked")

    user = await get_user_by_id(db, uuid.UUID(payload["sub"]))
    if user is None:
        raise UnauthorizedException("User no longer exists")

    if not user.is_active:
        raise ForbiddenException("User account is inactive")

    return user


def require_role(minimum_role: UserRole):
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if not role_at_least(current_user.role, minimum_role):
            raise ForbiddenException("Insufficient role for this operation")
        return current_user

    return dependency
