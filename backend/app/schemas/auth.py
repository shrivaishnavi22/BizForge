"""
Authentication Request & Response Schemas for BizForge AI (Phase 9).
"""
from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, EmailStr

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    expires_in: int  # in seconds


class AuthStatusResponse(BaseModel):
    authenticated: bool
    user: Optional[UserResponse] = None

