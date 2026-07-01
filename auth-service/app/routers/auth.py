from fastapi import APIRouter, Depends, Request, status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import RateLimitException, UnauthorizedException
from app.core.logging import get_logger
from app.dependencies.auth import get_current_user
from app.dependencies.db import get_db
from app.dependencies.redis import get_redis
from app.models.user import User
from app.schemas.token import RefreshRequest, TokenPair
from app.schemas.user import UserLogin, UserRegister, UserResponse, UserUpdate
from app.services.auth_service import login_user, logout_user, refresh_tokens, register_user
from app.services.user_service import update_full_name

router = APIRouter(prefix="/auth", tags=["auth"])
logger = get_logger(__name__)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)) -> User:
    user = await register_user(db, payload)
    return user


@router.post("/login", response_model=TokenPair)
async def login(
    payload: UserLogin,
    request: Request,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> TokenPair:
    try:
        return await login_user(db, redis, payload.email, payload.password)
    except (UnauthorizedException, RateLimitException):
        logger.warning(
            "auth_login_failed",
            email=payload.email.lower(),
            ip=_client_ip(request),
        )
        raise


@router.post("/refresh", response_model=TokenPair)
async def refresh(
    payload: RefreshRequest,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
) -> TokenPair:
    return await refresh_tokens(db, redis, payload.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: RefreshRequest,
    current_user: User = Depends(get_current_user),
    redis: Redis = Depends(get_redis),
) -> None:
    await logout_user(redis, payload.refresh_token)


@router.get("/me", response_model=UserResponse)
async def read_me(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> User:
    return await update_full_name(db, current_user, payload.full_name)
