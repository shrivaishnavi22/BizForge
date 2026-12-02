"""
MongoDB Database Adapter for BizForge AI (Phase 9).
Provides MongoDB persistence when available, with explicit ping verification
and schema normalization.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.db.base import DatabaseAdapter

logger = logging.getLogger(__name__)


class MongoAdapter(DatabaseAdapter):
    """MongoDB persistence adapter."""

    def __init__(self, mongo_url: str = "mongodb://localhost:27017", db_name: str = "bizforge_ai"):
        self.mongo_url = mongo_url
        self.db_name = db_name
        self._client = None
        self._db = None
        self._connected = False
        self._init_connection()

    def _init_connection(self) -> None:
        try:
            import pymongo
            self._client = pymongo.MongoClient(
                self.mongo_url,
                serverSelectionTimeoutMS=1500,
                connectTimeoutMS=1500,
            )
            # Test ping
            self._client.admin.command("ping")
            self._db = self._client[self.db_name]
            self._connected = True
            logger.info(f"Connected to MongoDB at {self.mongo_url}/{self.db_name}")
        except Exception as exc:
            self._connected = False
            self._client = None
            self._db = None
            logger.debug(f"MongoDB not available: {exc}")

    def is_connected(self) -> bool:
        if not self._connected or self._client is None:
            return False
        try:
            self._client.admin.command("ping")
            return True
        except Exception:
            self._connected = False
            return False

    def get_backend_name(self) -> str:
        return "mongodb"

    # -----------------------------------------------------------------------
    # User Operations
    # -----------------------------------------------------------------------

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        if not self.is_connected():
            return None
        doc = self._db.users.find_one({"id": user_id}, {"_id": 0})
        return doc

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        if not self.is_connected():
            return None
        email_clean = email.strip().lower()
        doc = self._db.users.find_one({"email": {"$regex": f"^{email_clean}$", "$options": "i"}}, {"_id": 0})
        return doc

    def save_user(self, user_dict: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_connected():
            raise RuntimeError("MongoDB is not connected.")
        user_id = user_dict["id"]
        self._db.users.update_one({"id": user_id}, {"$set": user_dict}, upsert=True)
        return user_dict

    def list_users(self) -> List[Dict[str, Any]]:
        if not self.is_connected():
            return []
        cursor = self._db.users.find({}, {"_id": 0})
        return list(cursor)

    def delete_user(self, user_id: str) -> bool:
        if not self.is_connected():
            return False
        res = self._db.users.delete_one({"id": user_id})
        return res.deleted_count > 0

    # -----------------------------------------------------------------------
    # Project Operations
    # -----------------------------------------------------------------------

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        if not self.is_connected():
            return None
        doc = self._db.projects.find_one({"id": project_id}, {"_id": 0})
        return doc

    def save_project(self, project_dict: Dict[str, Any]) -> Dict[str, Any]:
        if not self.is_connected():
            raise RuntimeError("MongoDB is not connected.")
        project_id = project_dict["id"]
        self._db.projects.update_one({"id": project_id}, {"$set": project_dict}, upsert=True)
        return project_dict

    def list_projects(self) -> List[Dict[str, Any]]:
        if not self.is_connected():
            return []
        cursor = self._db.projects.find({}, {"_id": 0})
        return list(cursor)

    def delete_project(self, project_id: str) -> bool:
        if not self.is_connected():
            return False
        res = self._db.projects.delete_one({"id": project_id})
        return res.deleted_count > 0

    # -----------------------------------------------------------------------
    # Settings Operations
    # -----------------------------------------------------------------------

    def get_setting(self, key: str) -> Optional[Any]:
        if not self.is_connected():
            return None
        doc = self._db.settings.find_one({"key": key}, {"_id": 0})
        return doc.get("value") if doc else None

    def set_setting(self, key: str, value: Any) -> None:
        if not self.is_connected():
            raise RuntimeError("MongoDB is not connected.")
        self._db.settings.update_one({"key": key}, {"$set": {"key": key, "value": value}}, upsert=True)

    # -----------------------------------------------------------------------
    # Token Revocation Operations (Phase 9 Security)
    # -----------------------------------------------------------------------

    def revoke_token(self, jti: str, expires_at: float) -> None:
        if not self.is_connected():
            return
        self._db.revoked_tokens.update_one(
            {"jti": jti},
            {"$set": {"jti": jti, "expires_at": expires_at}},
            upsert=True,
        )

    def is_token_revoked(self, jti: str) -> bool:
        if not self.is_connected() or not jti:
            return False
        doc = self._db.revoked_tokens.find_one({"jti": jti})
        if not doc:
            return False
        import time
        return doc.get("expires_at", 0) > time.time()

