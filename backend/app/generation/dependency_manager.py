"""
Dependency Manager for BizForge AI Generated Projects.
Inspects system environments (Python 3.13, Node.js, npm) and verifies prerequisites.
Audits, verifies, and installs declared dependencies for generated backend & frontend.
"""
from __future__ import annotations

import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.log_manager import log_manager
from app.schemas.phase8 import DependencyStatus


# Known package name mappings (pip requirement name -> import package name or distribution name)
NORM_MAP = {
    "python-multipart": "python_multipart",
    "uvicorn": "uvicorn",
    "fastapi": "fastapi",
    "pydantic": "pydantic",
    "pydantic-settings": "pydantic_settings",
    "httpx": "httpx",
    "pytest": "pytest",
    "pytest-asyncio": "pytest_asyncio",
}


def _normalize_pkg_name(name: str) -> str:
    """Normalize package names for comparison (PEP 503)."""
    return re.sub(r"[-_.]+", "-", name).lower().strip()


class DependencyManager:
    """Checks and manages dependencies for generated applications."""

    @staticmethod
    def check_prerequisites() -> Dict[str, Any]:
        """Check if python, node, and npm are available in the host environment."""
        python_version = sys.version.split()[0]
        node_path = shutil.which("node")
        npm_path = shutil.which("npm") or shutil.which("npm.cmd")

        node_version = None
        if node_path:
            try:
                res = subprocess.run([node_path, "--version"], capture_output=True, text=True, timeout=5)
                if res.returncode == 0:
                    node_version = res.stdout.strip()
            except Exception:
                pass

        return {
            "python_executable": sys.executable,
            "python_version": python_version,
            "python_ready": True,
            "node_available": bool(node_path),
            "node_version": node_version,
            "npm_available": bool(npm_path),
        }

    @staticmethod
    def resolve_project_dir(project_name_or_dir: Any) -> Path:
        """Resolve a Path or project name to an absolute Path."""
        if isinstance(project_name_or_dir, Path):
            return project_name_or_dir.resolve()
        if isinstance(project_name_or_dir, str):
            # Check if it's already an existing directory path
            p = Path(project_name_or_dir)
            if p.exists() and p.is_dir():
                return p.resolve()
            slug = sanitize_project_name(project_name_or_dir)
            return file_manager.get_project_dir(slug).resolve()
        raise ValueError(f"Invalid project identifier: {project_name_or_dir}")

    # -----------------------------------------------------------------------
    # Python Dependencies
    # -----------------------------------------------------------------------

    def get_python_requirements(self, project_name_or_dir: Any) -> List[str]:
        """Extract declared requirements from backend/requirements.txt."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        req_file = p_dir / "backend" / "requirements.txt"
        if not req_file.exists():
            # Check root requirements.txt if backend/ doesn't exist
            req_file = p_dir / "requirements.txt"
            if not req_file.exists():
                return []

        declared = []
        try:
            with open(req_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    # Strip version specifiers like ==, >=, <=, ~=, <, >
                    pkg = re.split(r"[><=~!]", line)[0].strip()
                    if pkg:
                        declared.append(pkg)
        except Exception:
            pass
        return declared

    def check_missing_python_deps(self, project_name_or_dir: Any) -> List[str]:
        """Check which declared Python dependencies are not installed in the environment."""
        requirements = self.get_python_requirements(project_name_or_dir)
        if not requirements:
            return []

        # Get set of all installed distributions in the current environment
        installed_dists = {_normalize_pkg_name(dist.metadata["Name"]) for dist in importlib.metadata.distributions()}

        missing = []
        for req in requirements:
            norm = _normalize_pkg_name(req)
            # Check direct match
            if norm in installed_dists:
                continue
            # Check alias / fallback
            alias = NORM_MAP.get(norm.replace("-", "_"), norm)
            if _normalize_pkg_name(alias) in installed_dists:
                continue
            # Try importing as a module
            mod_name = req.replace("-", "_")
            try:
                __import__(mod_name)
                continue
            except ImportError:
                missing.append(req)

        return missing

    def install_python_deps(self, project_name_or_dir: Any, packages: Optional[List[str]] = None) -> Dict[str, Any]:
        """Install declared or missing Python dependencies."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name

        # If packages not specified, inspect requirements.txt
        to_install = packages if packages is not None else self.check_missing_python_deps(p_dir)
        if not to_install:
            return {"success": True, "installed": [], "message": "All Python dependencies are already satisfied."}

        # Validate that packages are declared in requirements.txt (Safe dependency rule)
        declared = set(self.get_python_requirements(p_dir))
        if declared:
            invalid_pkgs = [p for p in to_install if _normalize_pkg_name(p) not in {_normalize_pkg_name(d) for d in declared}]
            if invalid_pkgs:
                err_msg = f"Security block: Cannot install undeclared packages: {invalid_pkgs}"
                log_manager.append_log(slug, "deps", err_msg)
                return {"success": False, "error": err_msg, "installed": []}

        cmd = [sys.executable, "-m", "pip", "install", *to_install]
        log_manager.append_log(slug, "deps", f"Starting pip install: {' '.join(to_install)}")

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            log_manager.append_log(slug, "deps", f"pip stdout:\n{res.stdout}")
            if res.stderr:
                log_manager.append_log(slug, "deps", f"pip stderr:\n{res.stderr}")

            if res.returncode == 0:
                return {
                    "success": True,
                    "installed": to_install,
                    "message": f"Successfully installed: {', '.join(to_install)}",
                }
            else:
                return {
                    "success": False,
                    "error": f"pip install exited with code {res.returncode}: {res.stderr.strip()}",
                    "installed": [],
                }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "pip install timed out after 120 seconds.", "installed": []}
        except Exception as e:
            return {"success": False, "error": f"Failed to run pip install: {str(e)}", "installed": []}

    # -----------------------------------------------------------------------
    # Node.js Dependencies
    # -----------------------------------------------------------------------

    def get_node_dependencies(self, project_name_or_dir: Any) -> Dict[str, str]:
        """Extract declared dependencies from frontend/package.json."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        pkg_file = p_dir / "frontend" / "package.json"
        if not pkg_file.exists():
            pkg_file = p_dir / "package.json"
            if not pkg_file.exists():
                return {}

        try:
            with open(pkg_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                deps = data.get("dependencies", {})
                dev_deps = data.get("devDependencies", {})
                merged = {**dev_deps, **deps}
                return merged
        except Exception:
            return {}

    def check_missing_node_deps(self, project_name_or_dir: Any) -> List[str]:
        """Check which declared npm packages are missing from node_modules."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        fe_dir = p_dir / "frontend"
        if not fe_dir.exists():
            fe_dir = p_dir

        pkg_json = fe_dir / "package.json"
        if not pkg_json.exists():
            return []

        node_modules = fe_dir / "node_modules"
        declared = self.get_node_dependencies(p_dir)
        if not declared:
            return []

        if not node_modules.exists() or not node_modules.is_dir():
            # All declared packages are missing
            return list(declared.keys())

        missing = []
        for pkg in declared.keys():
            # Handle scoped packages e.g. @vitejs/plugin-react
            pkg_path = node_modules / pkg
            if not pkg_path.exists():
                missing.append(pkg)

        return missing

    def install_node_deps(self, project_name_or_dir: Any) -> Dict[str, Any]:
        """Install declared Node dependencies using npm or junction linking."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        fe_dir = p_dir / "frontend"
        if not fe_dir.exists():
            fe_dir = p_dir

        pkg_json = fe_dir / "package.json"
        if not pkg_json.exists():
            return {"success": False, "error": "No package.json found in frontend directory."}

        node_modules = fe_dir / "node_modules"

        # Check if already satisfied
        missing = self.check_missing_node_deps(p_dir)
        if not missing and node_modules.exists():
            return {"success": True, "message": "All node dependencies are already satisfied."}

        # Optimization: Attempt Windows junction to sibling project node_modules for instant setup
        if not node_modules.exists() and sys.platform == "win32":
            candidates = [
                p_dir.parent / "Smart-Inventory-Manager" / "frontend" / "node_modules",
                p_dir.parent / "Alex-Developer-Portfolio" / "frontend" / "node_modules",
                p_dir.parent / "portfolio" / "frontend" / "node_modules",
            ]
            for cand in candidates:
                if cand.exists() and cand.is_dir():
                    try:
                        res = subprocess.run(
                            f'cmd /c mklink /J "{node_modules}" "{cand}"',
                            shell=True,
                            capture_output=True,
                            text=True,
                        )
                        if res.returncode == 0 and node_modules.exists():
                            log_manager.append_log(slug, "deps", f"Linked node_modules via junction to {cand}")
                            return {"success": True, "message": "Linked node_modules from sibling project cache."}
                    except Exception:
                        pass

        # Otherwise execute npm install
        npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
        log_manager.append_log(slug, "deps", f"Running '{npm_cmd} install' in {fe_dir}")

        try:
            res = subprocess.run(
                [npm_cmd, "install"],
                cwd=str(fe_dir),
                capture_output=True,
                text=True,
                timeout=180,
            )
            log_manager.append_log(slug, "deps", f"npm stdout:\n{res.stdout}")
            if res.stderr:
                log_manager.append_log(slug, "deps", f"npm stderr:\n{res.stderr}")

            if res.returncode == 0:
                return {"success": True, "message": "npm install completed successfully."}
            else:
                return {
                    "success": False,
                    "error": f"npm install exited with code {res.returncode}: {res.stderr.strip()}",
                }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "npm install timed out after 180 seconds."}
        except FileNotFoundError:
            return {"success": False, "error": f"{npm_cmd} not found on system PATH."}
        except Exception as e:
            return {"success": False, "error": f"Failed to run npm install: {str(e)}"}

    # -----------------------------------------------------------------------
    # Comprehensive Status
    # -----------------------------------------------------------------------

    def get_dependency_status(self, project_name_or_dir: Any) -> DependencyStatus:
        """Audit full dependency health for both Python and Node."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name

        missing_py = self.check_missing_python_deps(p_dir)
        missing_node = self.check_missing_node_deps(p_dir)

        install_log = log_manager.read_log(slug, "deps", max_lines=50)

        return DependencyStatus(
            project_name=slug,
            python_ok=(len(missing_py) == 0),
            node_ok=(len(missing_node) == 0),
            missing_python=missing_py,
            missing_node=missing_node,
            install_log=install_log if install_log else None,
        )


dependency_manager = DependencyManager()
