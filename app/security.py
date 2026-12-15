import hmac
from dataclasses import dataclass
from typing import Annotated

from fastapi import Header, HTTPException, status

from app.config import Settings, get_settings
from app.schemas import AccessLevel, UserRole

ROLE_ACCESS: dict[UserRole, set[AccessLevel]] = {
    UserRole.VIEWER: {AccessLevel.PUBLIC},
    UserRole.ANALYST: {AccessLevel.PUBLIC, AccessLevel.INTERNAL},
    UserRole.ADMIN: {AccessLevel.PUBLIC, AccessLevel.INTERNAL, AccessLevel.RESTRICTED},
}


@dataclass(frozen=True)
class Principal:
    role: UserRole
    subject: str = ""  # Assigned by the server from a validated key.

    def can_access(self, access_level: AccessLevel) -> bool:
        return access_level in ROLE_ACCESS[self.role]


def authenticate(api_key: str, settings: Settings) -> Principal | None:
    result = None
    for subject, user in settings.app_users.items():
        if hmac.compare_digest(api_key.encode(), user.key.get_secret_value().encode()):
            result = Principal(role=user.role, subject=subject)
    return result


def require_principal(
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
    x_role: Annotated[str | None, Header(alias="X-Role")] = None,
) -> Principal:
    principal = authenticate(x_api_key or "", get_settings())
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    # An old client may send X-Role, but it is never a source of authorization.
    if x_role is not None and x_role != principal.role.value:
        raise HTTPException(status_code=403, detail="Role does not match authenticated identity")
    return principal


def require_admin(principal: Principal) -> None:
    if principal.role is not UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required",
        )
