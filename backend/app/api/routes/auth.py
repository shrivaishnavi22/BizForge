"""
Authentication API Routes for BizForge AI (Phase 9).
Provides registration, login, logout, profile updates, and password changes.
"""
from __future__ import annotations

from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import bearer_scheme, get_current_user, get_optional_current_user
from app.core.config import get_settings
from app.core.security import create_access_token, decode_access_token
from app.db.manager import db_manager
from app.schemas.auth import AuthStatusResponse, LoginRequest, TokenResponse
from app.schemas.user import PasswordChangeRequest, UserCreate, UserInDB, UserResponse, UserUpdate
from app.services.user_service import user_service

router = APIRouter()
settings = get_settings()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate):
    """Register a new user account and return an access token."""
    try:
        user = user_service.create_user(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    token = create_access_token(
        data={"sub": user.id, "email": user.email, "role": user.role.value}
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user.to_response(),
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    """Authenticate with email and password, returning an access token."""
    user = user_service.authenticate_user(payload.email, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(
        data={"sub": user.id, "email": user.email, "role": user.role.value}
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=user.to_response(),
        expires_in=settings.jwt_access_token_expire_minutes * 60,
    )


@router.post("/logout")
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    current_user: UserInDB = Depends(get_current_user),
):
    """Log out the current user session and revoke the JWT token server-side."""
    if credentials and credentials.credentials:
        payload = decode_access_token(credentials.credentials)
        if payload and payload.get("jti"):
            import time
            exp = float(payload.get("exp", time.time() + 86400))
            db_manager.revoke_token(payload["jti"], exp)

    return JSONResponse(
        content={
            "status": "success",
            "message": f"User '{current_user.email}' logged out successfully and token has been revoked.",
        }
    )


@router.get("/me", response_model=UserResponse)
def get_current_user_profile(current_user: UserInDB = Depends(get_current_user)):
    """Retrieve profile of the currently authenticated user."""
    return current_user.to_response()


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: UserUpdate,
    current_user: UserInDB = Depends(get_current_user),
):
    """Update name or email of the currently authenticated user."""
    try:
        updated = user_service.update_profile(current_user.id, payload)
        if not updated:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        return updated.to_response()
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    current_user: UserInDB = Depends(get_current_user),
):
    """Change the authenticated user's password."""
    success = user_service.change_password(
        current_user.id, payload.current_password, payload.new_password
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password verification failed.",
        )
    return JSONResponse(
        content={"status": "success", "message": "Password changed successfully."}
    )


@router.get("/status", response_model=AuthStatusResponse)
def check_auth_status(optional_user: UserInDB = Depends(get_optional_current_user)):
    """Check whether the client holds a valid active session."""
    if optional_user:
        return AuthStatusResponse(authenticated=True, user=optional_user.to_response())
    return AuthStatusResponse(authenticated=False, user=None)

