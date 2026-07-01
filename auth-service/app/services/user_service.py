import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole


async def get_user_by_email(db: AsyncSession, email: str) -> User | None:
    result = await db.execute(select(User).where(User.email == email.lower()))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: uuid.UUID) -> User | None:
    result = await db.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def touch_last_login(db: AsyncSession, user: User) -> None:
    user.last_login_at = datetime.now(timezone.utc)
    await db.commit()


async def update_full_name(db: AsyncSession, user: User, full_name: str) -> User:
    user.full_name = full_name
    await db.commit()
    await db.refresh(user)
    return user


async def list_users(db: AsyncSession, *, page: int, page_size: int) -> tuple[list[User], int]:
    total_result = await db.execute(select(func.count()).select_from(User))
    total_count = total_result.scalar_one()

    result = await db.execute(
        select(User).order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    )
    users = list(result.scalars().all())
    return users, total_count


async def update_user_role(db: AsyncSession, user: User, role: UserRole) -> User:
    user.role = role
    await db.commit()
    await db.refresh(user)
    return user
