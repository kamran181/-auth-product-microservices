import uuid

import pytest

from app.core.security import (
    TokenType,
    TokenValidationError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import UserRole, role_at_least


def test_hash_password_produces_different_hash_each_time() -> None:
    hashed_a = hash_password("SuperSecret1")
    hashed_b = hash_password("SuperSecret1")
    assert hashed_a != hashed_b


def test_verify_password_success_and_failure() -> None:
    hashed = hash_password("SuperSecret1")
    assert verify_password("SuperSecret1", hashed) is True
    assert verify_password("WrongPassword1", hashed) is False


def test_access_token_encode_decode_roundtrip() -> None:
    user_id = uuid.uuid4()
    token, _expire = create_access_token(user_id=user_id, email="a@example.com", role="customer")
    payload = decode_token(token, expected_type=TokenType.ACCESS)
    assert payload["sub"] == str(user_id)
    assert payload["email"] == "a@example.com"
    assert payload["role"] == "customer"
    assert payload["type"] == "access"


def test_refresh_token_encode_decode_roundtrip() -> None:
    user_id = uuid.uuid4()
    token, jti, _expire = create_refresh_token(user_id=user_id, email="a@example.com", role="customer")
    payload = decode_token(token, expected_type=TokenType.REFRESH)
    assert payload["jti"] == jti
    assert payload["type"] == "refresh"


def test_decode_token_wrong_type_raises() -> None:
    user_id = uuid.uuid4()
    token, _expire = create_access_token(user_id=user_id, email="a@example.com", role="customer")
    with pytest.raises(TokenValidationError):
        decode_token(token, expected_type=TokenType.REFRESH)


def test_decode_invalid_token_raises() -> None:
    with pytest.raises(TokenValidationError):
        decode_token("not-a-valid-token")


@pytest.mark.parametrize(
    ("role", "minimum", "expected"),
    [
        (UserRole.CUSTOMER, UserRole.CUSTOMER, True),
        (UserRole.CUSTOMER, UserRole.ADMIN, False),
        (UserRole.ADMIN, UserRole.CUSTOMER, True),
        (UserRole.ADMIN, UserRole.SUPER_ADMIN, False),
        (UserRole.SUPER_ADMIN, UserRole.ADMIN, True),
    ],
)
def test_role_at_least(role: UserRole, minimum: UserRole, expected: bool) -> None:
    assert role_at_least(role, minimum) is expected
