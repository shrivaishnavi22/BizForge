"""
Phase 1 Regression Tests: Template Reliability, Variable Substitution, and On-Disk Validation.

Covers all 6 supported templates:
  1. portfolio
  2. crm
  3. inventory
  4. tasks
  5. ecommerce
  6. landing
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

from app.generation.file_manager import file_manager
from app.generation.generator import generation_service
from app.generation.template_engine import template_engine
from app.generation.validation import code_validator

ALL_TEMPLATE_TYPES = ["portfolio", "crm", "inventory", "tasks", "ecommerce", "landing"]

REQUIRED_ENTRY_POINTS = [
    "backend/app/main.py",
    "backend/app/core/config.py",
    "backend/requirements.txt",
    "frontend/package.json",
    "frontend/vite.config.js",
    "frontend/index.html",
    "frontend/src/main.jsx",
    "frontend/src/App.jsx",
    "README.md",
]


def _resolve_relative_import(importer_path: str, import_spec: str) -> list[str]:
    base_dir = importer_path.rsplit("/", 1)[0] if "/" in importer_path else ""
    parts = (f"{base_dir}/{import_spec}" if base_dir else import_spec).split("/")
    norm: list[str] = []
    for part in parts:
        if part == "..":
            if norm:
                norm.pop()
        elif part != "." and part != "":
            norm.append(part)
    rel = "/".join(norm)
    return [rel, f"{rel}.js", f"{rel}.jsx", f"{rel}/index.js", f"{rel}/index.jsx"]


@pytest.mark.parametrize("project_type", ALL_TEMPLATE_TYPES)
def test_template_required_entry_points_and_code_validator(project_type: str):
    files = template_engine.get_project_files(
        project_type=project_type,
        project_name="BizForge Regression App",
        project_plan={"project_name": "BizForge Regression App"},
    )
    for req in REQUIRED_ENTRY_POINTS:
        assert req in files, f"[{project_type}] Missing required entry point: {req}"
        assert files[req].strip(), f"[{project_type}] Empty required file: {req}"

    val = code_validator.validate_generated_files(files)
    assert val.is_valid, f"[{project_type}] Validation failed: {val.errors}"


@pytest.mark.parametrize("project_type", ALL_TEMPLATE_TYPES)
def test_template_python_ast_validity(project_type: str):
    files = template_engine.get_project_files(
        project_type=project_type,
        project_name="BizForge Regression App",
        project_plan={"project_name": "BizForge Regression App"},
    )
    py_files = [p for p in files if p.endswith(".py")]
    assert len(py_files) > 0
    for path in py_files:
        ast.parse(files[path], filename=path)


@pytest.mark.parametrize("project_type", ALL_TEMPLATE_TYPES)
def test_template_package_json_consistency(project_type: str):
    files = template_engine.get_project_files(
        project_type=project_type,
        project_name="BizForge Regression App",
        project_plan={"project_name": "BizForge Regression App"},
    )
    pkg = json.loads(files["frontend/package.json"])
    assert "scripts" in pkg
    assert "dev" in pkg["scripts"]
    assert "build" in pkg["scripts"]
    assert "react" in pkg.get("dependencies", {})
    assert "react-dom" in pkg.get("dependencies", {})
    dev_deps = pkg.get("devDependencies", {})
    assert "vite" in dev_deps
    assert "@vitejs/plugin-react" in dev_deps


@pytest.mark.parametrize("project_type", ALL_TEMPLATE_TYPES)
def test_template_no_uninterpolated_placeholders_or_broken_imports(project_type: str):
    files = template_engine.get_project_files(
        project_type=project_type,
        project_name="Alex's AI Showcase",
        project_plan={"project_name": "Alex's AI Showcase"},
    )
    placeholder_re = re.compile(r"\{(?:project_name|app_name|slug|project_plan|description)\}")
    import_re = re.compile(r"""from\s+['"](\.[^'"]+)['"]""")

    for path, content in files.items():
        if path.endswith((".js", ".jsx", ".html")):
            match = placeholder_re.search(content)
            assert match is None, (
                f"[{project_type}] Uninterpolated placeholder '{match.group(0)}' in {path}"
            )

        if path.endswith((".js", ".jsx")):
            for imp_match in import_re.finditer(content):
                candidates = _resolve_relative_import(path, imp_match.group(1))
                assert any(c in files for c in candidates), (
                    f"[{project_type}] Broken relative import '{imp_match.group(1)}' in {path}"
                )


def test_portfolio_template_project_name_regression():
    """Specific regression test for App.jsx:244 ReferenceError: project_name is not defined."""
    files = template_engine.get_project_files(
        project_type="portfolio",
        project_name="Alex's AI Portfolio",
        project_plan={"project_name": "Alex's AI Portfolio"},
    )
    app_jsx = files["frontend/src/App.jsx"]
    assert "{project_name}" not in app_jsx
    assert "Alex's AI Portfolio" in app_jsx
    assert re.search(r"(?<![.\w])project_name(?![.\w])", app_jsx) is None


def test_generation_service_validate_project_uses_disk_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Ensure generation_service.validate_project inspects actual files on disk, not hardcoded Inventory."""
    monkeypatch.setattr(file_manager, "workspace_root", tmp_path)

    # Missing project returns invalid
    missing_res = generation_service.validate_project("nonexistent-project-xyz")
    assert missing_res["is_valid"] is False
    assert any("not found" in e.lower() for e in missing_res["errors"])

    # Valid portfolio written to disk
    slug = "my-disk-portfolio"
    portfolio_files = template_engine.get_project_files("portfolio", "My Disk Portfolio")
    for rel_path, content in portfolio_files.items():
        file_manager.write_file(slug, rel_path, content)

    ok_res = generation_service.validate_project(slug)
    assert ok_res["is_valid"] is True
    assert ok_res["stats"]["total_files"] == len(portfolio_files)

    # Corrupt a Python file on disk — validate_project must detect it
    file_manager.write_file(slug, "backend/app/main.py", "def broken(:\n    pass\n")
    bad_res = generation_service.validate_project(slug)
    assert bad_res["is_valid"] is False
    assert any("syntax" in e.lower() for e in bad_res["errors"])
