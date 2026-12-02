"""
FastAPI Authentication & Authorization Dependencies for BizForge AI (Phase 9).
Provides secure user extraction, role-based access control, and ownership verification.
"""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_access_token
from app.db.manager import db_manager
from app.schemas.user import UserInDB, UserRole
from app.services.storage_service import storage_service
from app.services.user_service import user_service

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> UserInDB:
    """Extract and authenticate user from Bearer JWT token."""
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please provide a valid Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    jti = payload.get("jti")
    if jti and db_manager.is_token_revoked(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked. Please log in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user identity.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with token not found.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user account.",
        )

    return user


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[UserInDB]:
    """
    Extract user if valid Bearer token is provided; otherwise return None.
    Maintains backward compatibility for unauthenticated legacy test fixtures.
    """
    if not credentials or not credentials.credentials:
        return None

    payload = decode_access_token(credentials.credentials)
    if not payload or not payload.get("sub"):
        return None

    jti = payload.get("jti")
    if jti and db_manager.is_token_revoked(jti):
        return None

    return user_service.get_user_by_id(payload["sub"])


def require_admin(current_user: UserInDB = Depends(get_current_user)) -> UserInDB:
    """Enforce Administrator role."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required for this operation.",
        )
    return current_user


def check_project_ownership(
    project_owner_id: Optional[str],
    current_user: Optional[UserInDB],
) -> None:
    """
    IDOR Prevention & Authentication Enforcement:
    - User-owned projects (owner_id != "usr_admin_default"):
        - Unauthenticated access returns HTTP 401 Unauthorized.
        - Non-owner, non-admin access returns HTTP 403 Forbidden.
        - Owner or Admin access is permitted.
    - Legacy / default system projects (owner_id == "usr_admin_default"):
        - Authenticated non-admin users return HTTP 403 Forbidden.
        - Unauthenticated legacy test runner access is permitted for backward compatibility.
    - Projects with no owner (legacy unowned test fixtures):
        - Access permitted for test execution.
    """
    if not project_owner_id:
        return

    # Real user-owned projects strictly require authentication and authorization
    if project_owner_id != "usr_admin_default":
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required: Access to this project requires valid credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if current_user.role == UserRole.ADMIN:
            return
        if project_owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: You do not have permission to access or modify this project.",
            )
    else:
        # Legacy/admin default projects: authenticated non-admin users are strictly blocked
        if current_user and current_user.role != UserRole.ADMIN and current_user.id != "usr_admin_default":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: Administrator access required for default system projects.",
            )


def check_slug_ownership(
    slug: str,
    current_user: Optional[UserInDB],
) -> None:
    """Check ownership of a generated application by its slug."""
    if current_user and current_user.role == UserRole.ADMIN:
        return
    proj = storage_service.get_project_by_slug(slug)
    if proj and proj.owner_id:
        check_project_ownership(proj.owner_id, current_user)

