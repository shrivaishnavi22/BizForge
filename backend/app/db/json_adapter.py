"""
Thread-safe JSON Database Adapter for BizForge AI (Phase 9).
Provides local persistence for users, projects, and settings without external dependencies.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.db.base import DatabaseAdapter

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"


class JSONAdapter(DatabaseAdapter):
    """Local JSON file-based database adapter."""

    def __init__(self, data_dir: Path = DATA_DIR):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.users_file = self.data_dir / "users.json"
        self.projects_file = self.data_dir / "projects.json"
        self.settings_file = self.data_dir / "settings.json"
        self.revoked_tokens_file = self.data_dir / "revoked_tokens.json"
        self._lock = threading.Lock()
        self._ensure_files()

    def _ensure_files(self) -> None:
        for f in (self.users_file, self.projects_file, self.settings_file, self.revoked_tokens_file):
            if not f.exists():
                with open(f, "w", encoding="utf-8") as fh:
                    json.dump({}, fh, indent=2)

    def is_connected(self) -> bool:
        return self.data_dir.exists()

    def get_backend_name(self) -> str:
        return "json"

    # -----------------------------------------------------------------------
    # Low-level I/O
    # -----------------------------------------------------------------------

    def _read(self, file_path: Path) -> Dict[str, Any]:
        with self._lock:
            if not file_path.exists():
                return {}
            try:
                with open(file_path, "r", encoding="utf-8") as fh:
                    return json.load(fh)
            except Exception:
                return {}

    def _write(self, file_path: Path, data: Dict[str, Any]) -> None:
        with self._lock:
            temp_file = file_path.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, ensure_ascii=False)
            for attempt in range(5):
                try:
                    os.replace(temp_file, file_path)
                    break
                except (PermissionError, OSError):
                    if attempt == 4:
                        with open(file_path, "w", encoding="utf-8") as fh:
                            json.dump(data, fh, indent=2, ensure_ascii=False)
                        try:
                            if temp_file.exists():
                                temp_file.unlink()
                        except Exception:
                            pass
                        break
                    time.sleep(0.05 * (attempt + 1))

    # -----------------------------------------------------------------------
    # User Operations
    # -----------------------------------------------------------------------

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        users = self._read(self.users_file)
        return users.get(user_id)

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        email_clean = email.strip().lower()
        users = self._read(self.users_file)
        for u in users.values():
            if u.get("email", "").strip().lower() == email_clean:
                return u
        return None

    def save_user(self, user_dict: Dict[str, Any]) -> Dict[str, Any]:
        user_id = user_dict["id"]
        users = self._read(self.users_file)
        users[user_id] = user_dict
        self._write(self.users_file, users)
        return user_dict

    def list_users(self) -> List[Dict[str, Any]]:
        users = self._read(self.users_file)
        return list(users.values())

    def delete_user(self, user_id: str) -> bool:
        users = self._read(self.users_file)
        if user_id in users:
            del users[user_id]
            self._write(self.users_file, users)
            return True
        return False

    # -----------------------------------------------------------------------
    # Project Operations
    # -----------------------------------------------------------------------

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        projects = self._read(self.projects_file)
        return projects.get(project_id)

    def save_project(self, project_dict: Dict[str, Any]) -> Dict[str, Any]:
        project_id = project_dict["id"]
        projects = self._read(self.projects_file)
        projects[project_id] = project_dict
        self._write(self.projects_file, projects)
        return project_dict

    def list_projects(self) -> List[Dict[str, Any]]:
        projects = self._read(self.projects_file)
        return list(projects.values())

    def delete_project(self, project_id: str) -> bool:
        projects = self._read(self.projects_file)
        if project_id in projects:
            del projects[project_id]
            self._write(self.projects_file, projects)
            return True
        return False

    # -----------------------------------------------------------------------
    # Settings Operations
    # -----------------------------------------------------------------------

    def get_setting(self, key: str) -> Optional[Any]:
        settings = self._read(self.settings_file)
        return settings.get(key)

    def set_setting(self, key: str, value: Any) -> None:
        settings = self._read(self.settings_file)
        settings[key] = value
        self._write(self.settings_file, settings)

    # -----------------------------------------------------------------------
    # Token Revocation Operations (Phase 9 Security)
    # -----------------------------------------------------------------------

    def revoke_token(self, jti: str, expires_at: float) -> None:
        revoked = self._read(self.revoked_tokens_file)
        # Prune expired tokens to keep file lightweight
        now = time.time()
        active_revoked = {k: v for k, v in revoked.items() if v > now}
        active_revoked[jti] = expires_at
        self._write(self.revoked_tokens_file, active_revoked)

    def is_token_revoked(self, jti: str) -> bool:
        if not jti:
            return False
        revoked = self._read(self.revoked_tokens_file)
        expires_at = revoked.get(jti)
        if not expires_at:
            return False
        if time.time() > expires_at:
            # Token expired naturally
            return False
        return True

