import uuid

from pydantic import BaseModel

from app.core.roles import UserRole


class AuthContext(BaseModel):
    """Identity extracted from a validated JWT — no DB lookup performed."""

    user_id: uuid.UUID
    email: str
    role: UserRole
