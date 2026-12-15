from app.schemas import AccessLevel, UserRole
from app.security import Principal


def test_viewer_can_only_access_public_documents() -> None:
    principal = Principal(UserRole.VIEWER)
    assert principal.can_access(AccessLevel.PUBLIC)
    assert not principal.can_access(AccessLevel.INTERNAL)
    assert not principal.can_access(AccessLevel.RESTRICTED)


def test_admin_can_access_all_document_levels() -> None:
    principal = Principal(UserRole.ADMIN)
    assert all(principal.can_access(level) for level in AccessLevel)
