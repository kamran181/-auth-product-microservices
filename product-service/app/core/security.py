from typing import Any

from jose import JWTError, jwt

from app.core.config import settings


class TokenValidationError(Exception):
    pass


def decode_access_token(token: str) -> dict[str, Any]:
    """Validate a JWT issued by the Auth Service using the shared HS256 secret.

    No database lookup is performed here by design — the Product Service trusts
    the signature and claims embedded by the Auth Service.
    """
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as exc:
        raise TokenValidationError("Invalid or expired token") from exc

    if payload.get("type") != "access":
        raise TokenValidationError("Unexpected token type")

    return payload
