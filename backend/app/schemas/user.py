"""
User Models and Schemas for BizForge AI (Phase 9).
Defines user entity, roles, validation rules, and sanitized response representations.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


def validate_password_complexity(v: str) -> str:
    """Enforce minimum 8 characters, at least 1 letter, and at least 1 number or special character."""
    if len(v) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[a-zA-Z]", v):
        raise ValueError("Password must contain at least one alphabetical letter.")
    if not re.search(r"[\d\W_]", v):
        raise ValueError("Password must contain at least one number or special character.")
    return v


class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"


class UserBase(BaseModel):
    email: EmailStr
    full_name: str
    role: UserRole = UserRole.USER
    is_active: bool = True


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, description="User password (min 8 characters with letters & numbers/symbols)")
    full_name: str = Field(..., min_length=1, description="Full name of user")
    role: Optional[UserRole] = UserRole.USER

    @field_validator("password")
    @classmethod
    def check_password_strength(cls, v: str) -> str:
        return validate_password_complexity(v)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, min_length=1)


class UserRoleUpdate(BaseModel):
    role: UserRole


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, description="New password (min 8 characters with letters & numbers/symbols)")

    @field_validator("new_password")
    @classmethod
    def check_new_password_strength(cls, v: str) -> str:
        return validate_password_complexity(v)


class UserResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    role: UserRole
    is_active: bool
    created_at: str
    updated_at: str
    is_default_password: bool = False


class UserInDB(UserBase):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    hashed_password: str
    is_default_password: bool = False
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_response(self) -> UserResponse:
        return UserResponse(
            id=self.id,
            email=self.email,
            full_name=self.full_name,
            role=self.role,
            is_active=self.is_active,
            created_at=self.created_at,
            updated_at=self.updated_at,
            is_default_password=self.is_default_password,
        )

