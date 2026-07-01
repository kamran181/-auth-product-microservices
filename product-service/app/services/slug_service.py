import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import DeclarativeBase

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def slugify(text: str) -> str:
    slug = text.strip().lower()
    slug = _NON_ALNUM_RE.sub("-", slug)
    return slug.strip("-")


async def generate_unique_slug(db: AsyncSession, model: type[DeclarativeBase], name: str) -> str:
    base_slug = slugify(name)
    slug = base_slug
    suffix = 2
    while True:
        result = await db.execute(select(model.id).where(model.slug == slug))
        if result.scalar_one_or_none() is None:
            return slug
        slug = f"{base_slug}-{suffix}"
        suffix += 1
