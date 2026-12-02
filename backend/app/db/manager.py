"""
Database Manager for BizForge AI (Phase 9).
Handles adapter selection (auto, mongodb, json), health probes,
and seamless fallback.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from app.core.config import get_settings
from app.db.base import DatabaseAdapter
from app.db.json_adapter import JSONAdapter
from app.db.mongo_adapter import MongoAdapter

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Manages database connection lifecycle and active persistence adapter."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.json_adapter = JSONAdapter()
        self.mongo_adapter = MongoAdapter(
            mongo_url=self.settings.mongodb_url,
            db_name=self.settings.mongodb_db_name,
        )
        self._active_adapter: DatabaseAdapter = self._select_adapter()

    def _select_adapter(self) -> DatabaseAdapter:
        mode = (self.settings.database_backend or "auto").lower()

        if mode == "mongodb":
            if self.mongo_adapter.is_connected():
                return self.mongo_adapter
            logger.warning("MongoDB configured but unavailable. Falling back to JSON adapter.")
            return self.json_adapter

        elif mode == "auto":
            if self.mongo_adapter.is_connected():
                logger.info("MongoDB live. Using MongoDB adapter.")
                return self.mongo_adapter
            return self.json_adapter

        else:
            return self.json_adapter

    def get_adapter(self) -> DatabaseAdapter:
        """Return the active database adapter, re-evaluating auto status if needed."""
        # If in auto mode and active is json, check if mongo came online
        if self.settings.database_backend.lower() == "auto" and self._active_adapter == self.json_adapter:
            if self.mongo_adapter.is_connected():
                self._active_adapter = self.mongo_adapter

        return self._active_adapter

    def get_health(self) -> Dict[str, Any]:
        """Return real database health and connection status."""
        mongo_live = self.mongo_adapter.is_connected()
        active = self.get_adapter()
        return {
            "configured_backend": self.settings.database_backend,
            "active_backend": active.get_backend_name(),
            "connected": active.is_connected(),
            "mongodb_available": mongo_live,
            "mongodb_url": self.settings.mongodb_url if mongo_live else "offline",
        }

    def sync_json_to_mongo(self) -> Dict[str, Any]:
        """Copy all records from JSON files to MongoDB if MongoDB is online."""
        if not self.mongo_adapter.is_connected():
            return {"success": False, "error": "MongoDB is not connected."}

        users = self.json_adapter.list_users()
        for u in users:
            self.mongo_adapter.save_user(u)

        projects = self.json_adapter.list_projects()
        for p in projects:
            self.mongo_adapter.save_project(p)

        return {
            "success": True,
            "migrated_users": len(users),
            "migrated_projects": len(projects),
        }

    def revoke_token(self, jti: str, expires_at: float) -> None:
        """Revoke a token in the active adapter."""
        self.get_adapter().revoke_token(jti, expires_at)

    def is_token_revoked(self, jti: str) -> bool:
        """Check if token is revoked in the active adapter."""
        return self.get_adapter().is_token_revoked(jti)


db_manager = DatabaseManager()

