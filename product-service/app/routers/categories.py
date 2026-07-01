from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.roles import UserRole
from app.dependencies.auth import require_role
from app.dependencies.db import get_db
from app.schemas.category import CategoryCreate, CategoryResponse
from app.services.category_service import create_category, list_categories

router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryResponse])
async def get_categories(db: AsyncSession = Depends(get_db)) -> list[CategoryResponse]:
    categories = await list_categories(db)
    return [CategoryResponse.model_validate(category) for category in categories]


@router.post(
    "",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_role(UserRole.ADMIN))],
)
async def post_category(payload: CategoryCreate, db: AsyncSession = Depends(get_db)) -> CategoryResponse:
    category = await create_category(db, payload)
    return CategoryResponse.model_validate(category)
