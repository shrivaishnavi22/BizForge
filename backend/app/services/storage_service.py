"""
Persistent Storage Service for BizForge AI Project Plans.
Stores projects in a JSON database file (backend/data/projects.json).
Provides an interface easily replaceable with MongoDB in Phase 3.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from app.schemas.project import ProjectPlan

STORAGE_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "projects.json"


class StorageService:
    """Thread-safe persistent JSON-based storage for project plans."""

    def __init__(self, file_path: Path = STORAGE_FILE) -> None:
        self.file_path = file_path
        self._lock = threading.Lock()
        self._ensure_storage()

    def _ensure_storage(self) -> None:
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=2)

    def _read_data(self) -> Dict[str, dict]:
        with self._lock:
            try:
                if not self.file_path.exists():
                    return {}
                with open(self.file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}

    def _write_data(self, data: Dict[str, dict]) -> None:
        with self._lock:
            temp_file = self.file_path.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            for attempt in range(5):
                try:
                    os.replace(temp_file, self.file_path)
                    break
                except (PermissionError, OSError):
                    if attempt == 4:
                        with open(self.file_path, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2, ensure_ascii=False)
                        try:
                            if temp_file.exists():
                                temp_file.unlink()
                        except Exception:
                            pass
                        break
                    time.sleep(0.05 * (attempt + 1))

    def list_projects(
        self,
        category: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        owner_id: Optional[str] = None,
    ) -> List[ProjectPlan]:
        """Return all saved projects, optionally filtered, ordered by updated_at descending."""
        raw = self._read_data()
        projects: List[ProjectPlan] = []
        for item in raw.values():
            try:
                projects.append(ProjectPlan(**item))
            except Exception:
                continue
        projects.sort(key=lambda p: p.updated_at, reverse=True)

        if owner_id:
            projects = [p for p in projects if p.owner_id == owner_id]
        if category:
            cat_lower = category.lower()
            projects = [p for p in projects if cat_lower in (p.category or "").lower()]
        if status:
            projects = [p for p in projects if p.approval_status == status]
        if search:
            s = search.lower()
            projects = [
                p for p in projects
                if s in (p.project_name or "").lower()
                or s in (p.original_description or "").lower()
            ]

        return projects

    def get_project_stats(self, owner_id: Optional[str] = None) -> dict:
        """Return aggregate statistics for the dashboard, optionally filtered by owner."""
        raw = self._read_data()
        all_projects: List[ProjectPlan] = []
        for item in raw.values():
            try:
                plan = ProjectPlan(**item)
                if owner_id and plan.owner_id != owner_id:
                    continue
                all_projects.append(plan)
            except Exception:
                continue

        by_status: dict = {}
        by_category: dict = {}
        for p in all_projects:
            by_status[p.approval_status] = by_status.get(p.approval_status, 0) + 1
            cat_key = (p.category or "General").strip()
            by_category[cat_key] = by_category.get(cat_key, 0) + 1

        # 5 most recently updated
        sorted_projects = sorted(all_projects, key=lambda p: p.updated_at, reverse=True)
        recent = [
            {
                "id": p.id,
                "project_name": p.project_name,
                "category": p.category,
                "approval_status": p.approval_status,
                "updated_at": p.updated_at,
            }
            for p in sorted_projects[:5]
        ]

        return {
            "total": len(all_projects),
            "by_status": by_status,
            "by_category": by_category,
            "approved_count": by_status.get("approved", 0),
            "recent": recent,
        }

    def get_project(self, project_id: str) -> Optional[ProjectPlan]:
        """Fetch a single project by ID."""
        raw = self._read_data()
        item = raw.get(project_id)
        if not item:
            return None
        try:
            return ProjectPlan(**item)
        except Exception:
            return None

    def save_project(self, project: ProjectPlan) -> ProjectPlan:
        """Create or update a project plan."""
        data = self._read_data()
        project.updated_at = datetime.now(timezone.utc).isoformat()
        data[project.id] = project.model_dump()
        self._write_data(data)
        return project

    def get_project_by_slug(self, slug: str) -> Optional[ProjectPlan]:
        """Find a project plan whose sanitized name matches slug."""
        clean_target = slug.strip().lower()
        for p in self.list_projects():
            from app.generation.file_manager import sanitize_project_name
            if sanitize_project_name(p.project_name).lower() == clean_target:
                return p
        return None

    def delete_project(self, project_id: str) -> bool:
        """Remove a project plan."""
        data = self._read_data()
        if project_id in data:
            del data[project_id]
            self._write_data(data)
            return True
        return False


# Singleton instance
storage_service = StorageService()
