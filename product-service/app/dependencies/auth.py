import uuid

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.roles import UserRole, role_at_least
from app.core.security import TokenValidationError, decode_access_token
from app.schemas.auth_context import AuthContext

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthContext:
    if credentials is None:
        raise UnauthorizedException("Missing bearer token")

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenValidationError as exc:
        raise UnauthorizedException("Invalid or expired token") from exc

    try:
        return AuthContext(user_id=uuid.UUID(payload["sub"]), email=payload["email"], role=payload["role"])
    except (KeyError, ValueError) as exc:
        raise UnauthorizedException("Malformed token payload") from exc


def require_role(minimum_role: UserRole):
    async def dependency(auth_context: AuthContext = Depends(get_current_auth_context)) -> AuthContext:
        if not role_at_least(auth_context.role, minimum_role):
            raise ForbiddenException("Insufficient role for this operation")
        return auth_context

    return dependency


async def get_optional_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> AuthContext | None:
    if credentials is None:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        return AuthContext(user_id=uuid.UUID(payload["sub"]), email=payload["email"], role=payload["role"])
    except (TokenValidationError, KeyError, ValueError):
        return None
