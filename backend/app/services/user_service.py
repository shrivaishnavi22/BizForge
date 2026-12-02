"""
User Service for BizForge AI (Phase 9).
Handles user registration, authentication, password verification,
profile management, and initial administrative bootstrapping.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import List, Optional

from app.core.config import get_settings
from app.core.security import hash_password, verify_password
from app.db.manager import db_manager
from app.schemas.user import (
    UserCreate,
    UserInDB,
    UserResponse,
    UserRole,
    UserUpdate,
)

logger = logging.getLogger(__name__)
settings = get_settings()


class UserService:
    """Provides business logic for user management and authentication."""

    def __init__(self) -> None:
        self.ensure_default_admin()

    def get_adapter(self):
        return db_manager.get_adapter()

    def ensure_default_admin(self) -> UserInDB:
        """Create initial admin account if no admin exists, and migrate legacy projects."""
        adapter = self.get_adapter()
        existing = adapter.get_user_by_email(settings.admin_default_email)
        if existing:
            return UserInDB(**existing)

        # Create default admin
        admin_user = UserInDB(
            id="usr_admin_default",
            email=settings.admin_default_email,
            full_name="BizForge Administrator",
            role=UserRole.ADMIN,
            is_active=True,
            is_default_password=True,
            hashed_password=hash_password(settings.admin_default_password),
            created_at=datetime.now(timezone.utc).isoformat(),
            updated_at=datetime.now(timezone.utc).isoformat(),
        )
        adapter.save_user(admin_user.model_dump())
        logger.info(f"Default admin initialized: {settings.admin_default_email}")

        # Migrate existing projects to have owner_id set to default admin
        try:
            projects = adapter.list_projects()
            migrated_count = 0
            for p in projects:
                if not p.get("owner_id"):
                    p["owner_id"] = admin_user.id
                    adapter.save_project(p)
                    migrated_count += 1
            if migrated_count > 0:
                logger.info(f"Migrated {migrated_count} legacy projects to default admin ownership.")
        except Exception as exc:
            logger.warning(f"Project migration warning: {exc}")

        return admin_user

    def get_user_by_id(self, user_id: str) -> Optional[UserInDB]:
        data = self.get_adapter().get_user_by_id(user_id)
        return UserInDB(**data) if data else None

    def get_user_by_email(self, email: str) -> Optional[UserInDB]:
        data = self.get_adapter().get_user_by_email(email)
        return UserInDB(**data) if data else None

    def create_user(self, payload: UserCreate) -> UserInDB:
        """Register a new user after verifying email uniqueness. Always creates standard User role."""
        email_clean = payload.email.strip().lower()
        if self.get_user_by_email(email_clean):
            raise ValueError(f"User with email '{email_clean}' already exists.")

        # SECURITY: Public registration is strictly restricted to standard User role
        user = UserInDB(
            email=email_clean,
            full_name=payload.full_name.strip(),
            role=UserRole.USER,
            is_active=True,
            is_default_password=False,
            hashed_password=hash_password(payload.password),
        )
        self.get_adapter().save_user(user.model_dump())
        return user

    def authenticate_user(self, email: str, password: str) -> Optional[UserInDB]:
        """Verify user credentials and return UserInDB if valid, else None."""
        user = self.get_user_by_email(email)
        if not user or not user.is_active:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    def update_profile(self, user_id: str, payload: UserUpdate) -> Optional[UserInDB]:
        """Update user profile info (name, email)."""
        user = self.get_user_by_id(user_id)
        if not user:
            return None

        if payload.email and payload.email.lower() != user.email.lower():
            existing = self.get_user_by_email(payload.email)
            if existing and existing.id != user_id:
                raise ValueError(f"Email '{payload.email}' is already taken.")
            user.email = payload.email.strip().lower()

        if payload.full_name:
            user.full_name = payload.full_name.strip()

        user.updated_at = datetime.now(timezone.utc).isoformat()
        self.get_adapter().save_user(user.model_dump())
        return user

    def change_password(self, user_id: str, current_pass: str, new_pass: str) -> bool:
        """Change user password after verifying current password."""
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        if not verify_password(current_pass, user.hashed_password):
            return False

        user.hashed_password = hash_password(new_pass)
        user.is_default_password = False
        user.updated_at = datetime.now(timezone.utc).isoformat()
        self.get_adapter().save_user(user.model_dump())
        return True

    def update_role(self, user_id: str, role: UserRole) -> Optional[UserInDB]:
        """Admin action: update a user's role."""
        user = self.get_user_by_id(user_id)
        if not user:
            return None
        user.role = role
        user.updated_at = datetime.now(timezone.utc).isoformat()
        self.get_adapter().save_user(user.model_dump())
        return user

    def list_users(self) -> List[UserResponse]:
        """Return all users with sanitized response models."""
        raw = self.get_adapter().list_users()
        users: List[UserResponse] = []
        for u in raw:
            try:
                users.append(UserInDB(**u).to_response())
            except Exception:
                continue
        return users

    def delete_user(self, user_id: str) -> bool:
        return self.get_adapter().delete_user(user_id)


user_service = UserService()

