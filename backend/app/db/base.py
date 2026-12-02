"""
Abstract Base Database Adapter for BizForge AI (Phase 9).
Defines standard CRUD operations for users, projects, and settings.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class DatabaseAdapter(ABC):
    """Abstract database interface supported by JSON and MongoDB adapters."""

    @abstractmethod
    def is_connected(self) -> bool:
        """Return True if connection is alive and healthy."""
        pass

    @abstractmethod
    def get_backend_name(self) -> str:
        """Return name of database backend (e.g., 'json', 'mongodb')."""
        pass

    # -----------------------------------------------------------------------
    # User Operations
    # -----------------------------------------------------------------------

    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def save_user(self, user_dict: Dict[str, Any]) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_users(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def delete_user(self, user_id: str) -> bool:
        pass

    # -----------------------------------------------------------------------
    # Project Operations
    # -----------------------------------------------------------------------

    @abstractmethod
    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        pass

    @abstractmethod
    def save_project(self, project_dict: Dict[str, Any]) -> Dict[str, Any]:
        pass

    @abstractmethod
    def list_projects(self) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    def delete_project(self, project_id: str) -> bool:
        pass

    # -----------------------------------------------------------------------
    # Settings Operations
    # -----------------------------------------------------------------------

    @abstractmethod
    def get_setting(self, key: str) -> Optional[Any]:
        pass

    @abstractmethod
    def set_setting(self, key: str, value: Any) -> None:
        pass

    # -----------------------------------------------------------------------
    # Token Revocation Operations (Phase 9 Security)
    # -----------------------------------------------------------------------

    @abstractmethod
    def revoke_token(self, jti: str, expires_at: float) -> None:
        """Revoke a token by its unique identifier until its expiry timestamp."""
        pass

    @abstractmethod
    def is_token_revoked(self, jti: str) -> bool:
        """Return True if token has been revoked."""
        pass

