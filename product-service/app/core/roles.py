import enum


class UserRole(str, enum.Enum):
    CUSTOMER = "customer"
    ADMIN = "admin"
    SUPER_ADMIN = "super_admin"


ROLE_HIERARCHY: dict[UserRole, int] = {
    UserRole.CUSTOMER: 0,
    UserRole.ADMIN: 1,
    UserRole.SUPER_ADMIN: 2,
}


def role_at_least(role: UserRole, minimum: UserRole) -> bool:
    return ROLE_HIERARCHY[role] >= ROLE_HIERARCHY[minimum]
