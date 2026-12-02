"""
User Management API Routes for BizForge AI (Phase 9).
Administrator-only operations for user auditing, role updates, and account deletion.
"""
from __future__ import annotations

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse

from app.api.deps import get_current_user, require_admin
from app.schemas.user import UserInDB, UserResponse, UserRoleUpdate
from app.services.user_service import user_service

router = APIRouter()


@router.get("", response_model=List[UserResponse])
def list_all_users(admin: UserInDB = Depends(require_admin)):
    """Admin-only: Retrieve all registered user accounts."""
    return user_service.list_users()


@router.get("/{user_id}", response_model=UserResponse)
def get_user(
    user_id: str,
    current_user: UserInDB = Depends(get_current_user),
):
    """Retrieve user details by ID (Admin or self only)."""
    if current_user.role != "admin" and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this user profile.",
        )

    user = user_service.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return user.to_response()


@router.put("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: str,
    payload: UserRoleUpdate,
    admin: UserInDB = Depends(require_admin),
):
    """Admin-only: Update a user's role (admin or user)."""
    if admin.id == user_id and payload.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot revoke administrator permissions from your own account.",
        )

    updated = user_service.update_role(user_id, payload.role)
    if not updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return updated.to_response()


@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    admin: UserInDB = Depends(require_admin),
):
    """Admin-only: Remove a user account."""
    if admin.id == user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account.",
        )

    success = user_service.delete_user(user_id)
    if not success:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return JSONResponse(
        content={"status": "success", "message": f"User '{user_id}' deleted successfully."}
    )

