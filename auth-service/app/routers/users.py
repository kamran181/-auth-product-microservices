import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundException
from app.dependencies.auth import require_role
from app.dependencies.db import get_db
from app.dependencies.pagination import PaginationParams, pagination_params
from app.models.user import User, UserRole
from app.schemas.user import UserListResponse, UserResponse, UserRoleUpdate
from app.services.user_service import get_user_by_id, list_users, update_user_role

router = APIRouter(prefix="/auth", tags=["users"])


@router.get("/users", response_model=UserListResponse, dependencies=[Depends(require_role(UserRole.ADMIN))])
async def list_all_users(
    pagination: PaginationParams = Depends(pagination_params),
    db: AsyncSession = Depends(get_db),
) -> UserListResponse:
    users, total_count = await list_users(db, page=pagination.page, page_size=pagination.page_size)
    return UserListResponse(
        total_count=total_count,
        page=pagination.page,
        page_size=pagination.page_size,
        items=[UserResponse.model_validate(user) for user in users],
    )


@router.patch(
    "/users/{user_id}/role",
    response_model=UserResponse,
    dependencies=[Depends(require_role(UserRole.SUPER_ADMIN))],
)
async def change_user_role(
    user_id: uuid.UUID,
    payload: UserRoleUpdate,
    db: AsyncSession = Depends(get_db),
) -> User:
    user = await get_user_by_id(db, user_id)
    if user is None:
        raise NotFoundException("User not found")
    return await update_user_role(db, user, payload.role)
