"""
File Manager for BizForge AI Generated Projects Workspace.
Provides safe filesystem operations, directory traversal prevention,
project tree generation, and ZIP archive packaging.
"""
from __future__ import annotations

import io
import os
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent.parent.parent / "generated_projects"


def sanitize_project_name(name: str) -> str:
    """Convert human project name to a safe directory name (slug)."""
    clean = re.sub(r"[^\w\s-]", "", name).strip()
    clean = re.sub(r"[-\s]+", "-", clean)
    return clean or "BizForge-Project"


class FileManager:
    """Safely manages files and directories inside the generated_projects workspace."""

    def __init__(self, workspace_root: Path = WORKSPACE_ROOT) -> None:
        self.workspace_root = workspace_root
        self.workspace_root.mkdir(parents=True, exist_ok=True)

    def get_project_dir(self, project_name: str) -> Path:
        """Get the absolute path of a project folder, verifying it stays within workspace."""
        slug = sanitize_project_name(project_name)
        target = (self.workspace_root / slug).resolve()
        if not str(target).startswith(str(self.workspace_root.resolve())):
            raise ValueError(f"Path traversal detected: {project_name}")
        return target

    def project_exists(self, project_name: str) -> bool:
        """Check if a project directory exists on disk within workspace."""
        try:
            target = self.get_project_dir(project_name)
            return target.exists() and target.is_dir()
        except (ValueError, OSError):
            return False

    def ensure_project_dir(self, project_name: str) -> Path:
        """Ensure project directory exists."""
        project_dir = self.get_project_dir(project_name)
        project_dir.mkdir(parents=True, exist_ok=True)
        return project_dir

    def write_file(self, project_name: str, relative_path: str, content: str) -> Path:
        """
        Safely write a file inside a project folder.
        Prevents directory traversal attacks.
        """
        project_dir = self.get_project_dir(project_name)
        clean_rel = Path(relative_path).as_posix().lstrip("/\\")
        target_file = (project_dir / clean_rel).resolve()

        if not str(target_file).startswith(str(project_dir)):
            raise ValueError(f"Path traversal detected: {relative_path}")

        target_file.parent.mkdir(parents=True, exist_ok=True)
        with open(target_file, "w", encoding="utf-8") as f:
            f.write(content)

        return target_file

    def read_file(self, project_name: str, relative_path: str) -> Optional[str]:
        """Read a file from a generated project."""
        project_dir = self.get_project_dir(project_name)
        clean_rel = Path(relative_path).as_posix().lstrip("/\\")
        target_file = (project_dir / clean_rel).resolve()

        if not str(target_file).startswith(str(project_dir)) or not target_file.exists():
            return None

        try:
            with open(target_file, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return None

    def list_project_files(self, project_name: str) -> List[Dict[str, Any]]:
        """List all files in a generated project with relative paths and sizes."""
        project_dir = self.get_project_dir(project_name)
        if not project_dir.exists():
            return []

        files: List[Dict[str, Any]] = []
        for root, dirs, filenames in os.walk(project_dir):
            # Skip node_modules and __pycache__ if any
            dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "__pycache__", ".pytest_cache", "venv"}]
            for fname in filenames:
                file_path = Path(root) / fname
                rel_path = file_path.relative_to(project_dir).as_posix()
                try:
                    size = file_path.stat().st_size
                except Exception:
                    size = 0
                files.append({
                    "path": rel_path,
                    "name": fname,
                    "size": size,
                    "is_backend": rel_path.startswith("backend/"),
                    "is_frontend": rel_path.startswith("frontend/"),
                })
        return sorted(files, key=lambda x: x["path"])

    def get_file_tree(self, project_name: str) -> Dict[str, Any]:
        """Generate a hierarchical nested JSON tree for UI display."""
        files = self.list_project_files(project_name)
        tree: Dict[str, Any] = {"name": sanitize_project_name(project_name), "type": "directory", "children": {}}

        for item in files:
            parts = item["path"].split("/")
            curr = tree["children"]
            for i, part in enumerate(parts):
                if i == len(parts) - 1:
                    curr[part] = {
                        "name": part,
                        "type": "file",
                        "path": item["path"],
                        "size": item["size"],
                    }
                else:
                    if part not in curr:
                        curr[part] = {
                            "name": part,
                            "type": "directory",
                            "path": "/".join(parts[: i + 1]),
                            "children": {},
                        }
                    curr = curr[part]["children"]

        # Helper to convert nested dict to list of children
        def _to_list(node: Dict[str, Any]) -> Dict[str, Any]:
            if "children" in node:
                children_list = [_to_list(child) for child in node["children"].values()]
                # Directories first, then files
                children_list.sort(key=lambda x: (x["type"] != "directory", x["name"].lower()))
                node["children"] = children_list
            return node

        return _to_list(tree)

    def create_zip_archive(self, project_name: str) -> io.BytesIO:
        """Package the generated project into an in-memory ZIP archive."""
        project_dir = self.get_project_dir(project_name)
        if not project_dir.exists():
            raise FileNotFoundError(f"Project directory {project_dir} does not exist.")

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
            for root, dirs, files in os.walk(project_dir):
                # Filter out transient folders
                dirs[:] = [d for d in dirs if d not in {".git", "node_modules", "__pycache__", ".pytest_cache", "venv"}]
                for file in files:
                    file_path = Path(root) / file
                    archive_name = file_path.relative_to(project_dir.parent).as_posix()
                    zip_file.write(file_path, arcname=archive_name)

        buffer.seek(0)
        return buffer

    def list_all_generated_projects(self) -> List[Dict[str, Any]]:
        """List all generated project folders in the workspace."""
        if not self.workspace_root.exists():
            return []

        projects = []
        for item in self.workspace_root.iterdir():
            if item.is_dir() and not item.name.startswith("."):
                files = self.list_project_files(item.name)
                has_backend = any(f["path"].startswith("backend/") for f in files)
                has_frontend = any(f["path"].startswith("frontend/") for f in files)
                projects.append({
                    "slug": item.name,
                    "name": item.name.replace("-", " "),
                    "path": str(item),
                    "file_count": len(files),
                    "has_backend": has_backend,
                    "has_frontend": has_frontend,
                    "created_at": item.stat().st_ctime,
                })
        projects.sort(key=lambda x: x["created_at"], reverse=True)
        return projects


file_manager = FileManager()

