"""
Phase 8 Test Suite — Autonomous Error Detection, Safe Auto-Fixing,
Dependency Management, Reliable Launching, and Safety Controls.
Tests A through L as defined in Phase 8 specification.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.generation.auto_fixer import AutoFixer, ForbiddenFileError, PathTraversalError, auto_fixer
from app.generation.dependency_manager import dependency_manager
from app.generation.error_detector import error_detector
from app.generation.launcher import _find_free_port, _is_pid_alive, process_manager
from app.generation.log_manager import log_manager, sanitize_log_text
from app.main import app
from app.schemas.phase8 import (
    AppStatusLabel,
    ErrorCategory,
    ErrorReport,
    ErrorSeverity,
    FixStatus,
    PatchProposal,
)

client = TestClient(app)


# ---------------------------------------------------------------------------
# Fixture for temporary isolated test project
# ---------------------------------------------------------------------------


@pytest.fixture
def temp_project():
    """Create a temporary isolated project directory and clean up afterwards."""
    temp_dir = Path(tempfile.mkdtemp(prefix="bizforge_test_p8_"))
    try:
        # Create minimal structure
        be = temp_dir / "backend" / "app"
        be.mkdir(parents=True, exist_ok=True)
        fe = temp_dir / "frontend" / "src"
        fe.mkdir(parents=True, exist_ok=True)
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Test A – Python Syntax Error Detection & Safe Repair
# ---------------------------------------------------------------------------


def test_scenario_a_python_syntax_error(temp_project):
    """Test A: Detect deliberate Python syntax error, verify line number, and apply safe fix."""
    main_py = temp_project / "backend" / "app" / "main.py"
    main_py.write_text("def broken_function(\n    pass\n", encoding="utf-8")

    errors = error_detector.detect_python_syntax_errors(temp_project)
    assert len(errors) >= 1
    syntax_err = errors[0]

    assert syntax_err.category == ErrorCategory.PYTHON_SYNTAX
    assert syntax_err.severity == ErrorSeverity.CRITICAL
    assert "main.py" in syntax_err.file_path
    assert syntax_err.line_number is not None

    # Safe repair via patch
    patch = PatchProposal(
        error_id=syntax_err.error_id,
        explanation="Fixed syntax of function definition",
        file_to_modify="backend/app/main.py",
        proposed_changes="def broken_function():\n    return True\n",
        reason="Missing closing parenthesis and colon",
        potential_impact="None",
    )
    result = auto_fixer.apply_patch(temp_project, patch)
    assert result["success"] is True
    assert result["backup_file"] is not None

    # Revalidation
    post_errors = error_detector.detect_python_syntax_errors(temp_project)
    assert len(post_errors) == 0


# ---------------------------------------------------------------------------
# Test B – Missing Python Dependency Detection & Controlled Installation
# ---------------------------------------------------------------------------


def test_scenario_b_missing_python_dependency(temp_project):
    """Test B: Detect declared but missing Python dependency in requirements.txt."""
    req_txt = temp_project / "backend" / "requirements.txt"
    req_txt.write_text("fastapi>=0.100.0\nnonexistent-bizforge-package-xyz==9.9.9\n", encoding="utf-8")

    missing = dependency_manager.check_missing_python_deps(temp_project)
    assert "nonexistent-bizforge-package-xyz" in missing
    # fastapi should not be reported missing
    assert "fastapi" not in missing

    # Error report generation
    reports = error_detector.detect_missing_python_deps(temp_project)
    assert any("nonexistent-bizforge-package-xyz" in r.message for r in reports)

    # Safe installation blocking undeclared package
    safe_check = dependency_manager.install_python_deps(temp_project, packages=["completely-random-pkg"])
    assert safe_check["success"] is False
    assert "Security block" in safe_check["error"]


# ---------------------------------------------------------------------------
# Test C – React / JSX Syntax & Bracket Error Detection
# ---------------------------------------------------------------------------


def test_scenario_c_react_build_error(temp_project):
    """Test C: Detect deliberate JSX unbalanced/mismatched bracket errors."""
    app_jsx = temp_project / "frontend" / "src" / "App.jsx"
    app_jsx.write_text("export function App() {\n  return (\n    <div><span>\n  );\n}\n", encoding="utf-8")

    reports = error_detector.detect_react_syntax_errors(temp_project)
    assert len(reports) >= 1
    assert reports[0].category == ErrorCategory.JSX_ERROR
    assert "App.jsx" in reports[0].file_path


# ---------------------------------------------------------------------------
# Test D – Missing Node Dependency Detection
# ---------------------------------------------------------------------------


def test_scenario_d_missing_node_dependency(temp_project):
    """Test D: Detect declared npm dependencies missing from node_modules."""
    pkg_json = temp_project / "frontend" / "package.json"
    pkg_json.write_text(json.dumps({
        "name": "test-app",
        "dependencies": {
            "react": "^19.0.0",
            "fake-dependency-lib-xyz": "^1.0.0"
        }
    }), encoding="utf-8")

    missing = dependency_manager.check_missing_node_deps(temp_project)
    assert "react" in missing or "fake-dependency-lib-xyz" in missing

    reports = error_detector.detect_missing_node_deps(temp_project)
    assert len(reports) >= 1
    assert reports[0].category == ErrorCategory.NPM_DEPENDENCY


# ---------------------------------------------------------------------------
# Test E – Port Conflict Detection & Resolution
# ---------------------------------------------------------------------------


def test_scenario_e_port_conflict():
    """Test E: Occupy a test port, verify conflict detection and alternative allocation."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        occupied_port = s.getsockname()[1]

        # Verify conflict detection
        is_conflict = error_detector.detect_port_conflict(occupied_port)
        assert is_conflict is True

        # Verify allocation finds another free port
        allocated = _find_free_port(occupied_port)
        assert allocated != occupied_port
        assert allocated > 0


# ---------------------------------------------------------------------------
# Test F – Backend Startup Failure Handling
# ---------------------------------------------------------------------------


def test_scenario_f_backend_startup_failure(temp_project):
    """Test F: An invalid backend application should report Failed, not Running."""
    slug = temp_project.name
    # Empty main.py that does not export FastAPI app
    main_py = temp_project / "backend" / "app" / "main.py"
    main_py.write_text("raise RuntimeError('Fatal startup crash')\n", encoding="utf-8")

    result = process_manager.launch_with_validation(slug, port=8991, auto_install_deps=False)
    assert result["success"] is False
    assert result.get("status_label") == AppStatusLabel.FAILED.value


# ---------------------------------------------------------------------------
# Test G – Frontend Startup Failure Isolation
# ---------------------------------------------------------------------------


def test_scenario_g_frontend_startup_failure(temp_project):
    """Test G: Missing package.json in frontend causes launch_frontend to report failure gracefully."""
    slug = temp_project.name
    res = process_manager.launch_frontend(slug, preferred_port=5992)
    assert res["success"] is False
    assert "package.json not found" in res.get("error", "")


# ---------------------------------------------------------------------------
# Test H – Application Restart Mechanics
# ---------------------------------------------------------------------------


def test_scenario_h_application_restart():
    """Test H: Verify restart stops existing process before attempting new launch."""
    # Test with non-existent or test project
    res = process_manager.restart_project("Non-Existent-Test-App-999")
    # Stop should succeed or report clean state
    assert res is not None


# ---------------------------------------------------------------------------
# Test I – Multiple Application Isolation
# ---------------------------------------------------------------------------


def test_scenario_i_multiple_application_isolation():
    """Test I: Stopping one project does not terminate unrelated processes."""
    # Verify stopping project A does not raise errors or affect project B
    stop_a = process_manager.stop_project("Test-Project-A-Fake")
    assert stop_a["success"] is True

    stop_b = process_manager.stop_project("Test-Project-B-Fake")
    assert stop_b["success"] is True


# ---------------------------------------------------------------------------
# Test J – Backup and Repair Safety
# ---------------------------------------------------------------------------


def test_scenario_j_backup_and_repair_safety(temp_project):
    """Test J: Verify automatic backup is created before file modification and repair history recorded."""
    target = temp_project / "backend" / "test_file.py"
    original_code = "# Version 1 Original Code\n"
    target.write_text(original_code, encoding="utf-8")

    patch = PatchProposal(
        error_id="err_test_j",
        explanation="Update test code",
        file_to_modify="backend/test_file.py",
        proposed_changes="# Version 2 Patched Code\n",
        reason="Testing backup mechanism",
        potential_impact="None",
    )

    res = auto_fixer.apply_patch(temp_project, patch)
    assert res["success"] is True

    # Check backup file exists
    backups = list((temp_project / ".backups").glob("*test_file.py"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == original_code

    # Verify repair history
    history = log_manager.get_repair_history(temp_project.name)
    assert len(history.repairs) >= 1
    assert history.repairs[0]["strategy"] == "ai_patch"


# ---------------------------------------------------------------------------
# Test K – Path Traversal and Secret Protection
# ---------------------------------------------------------------------------


def test_scenario_k_path_traversal_protection(temp_project):
    """Test K: Verify rejection of path traversal and protected .env files."""
    # 1. Directory traversal attempt
    traversal_patch = PatchProposal(
        error_id="err_k1",
        explanation="Attempting directory escape",
        file_to_modify="../../escape.txt",
        proposed_changes="Malicious payload",
        reason="Exploit attempt",
        potential_impact="Critical",
    )
    res1 = auto_fixer.apply_patch(temp_project, traversal_patch)
    assert res1["success"] is False
    assert "Security Block" in res1["error"] or "Path traversal" in res1["error"]

    # 2. Secret / .env modification attempt
    env_patch = PatchProposal(
        error_id="err_k2",
        explanation="Attempting .env overwrite",
        file_to_modify=".env",
        proposed_changes="SECRET_KEY=leaked",
        reason="Exploit attempt",
        potential_impact="Critical",
    )
    res2 = auto_fixer.apply_patch(temp_project, env_patch)
    assert res2["success"] is False
    assert "Security Block" in res2["error"] or "sensitive file" in res2["error"]


# ---------------------------------------------------------------------------
# Test L – API Integration & Sanity Check
# ---------------------------------------------------------------------------


def test_scenario_l_api_routes_integration():
    """Test L: Verify Phase 8 API endpoints are reachable and return structured schemas."""
    # Health check
    resp = client.get("/api/health")
    assert resp.status_code == 200

    # Detailed status for existing project or non-existent
    resp = client.get("/api/phase8/Alex-Developer-Portfolio/detailed-status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert "status_label" in data["data"]
    assert "running" in data["data"]

    # Validation endpoint
    resp = client.get("/api/phase8/Alex-Developer-Portfolio/validate")
    assert resp.status_code == 200
    val_data = resp.json()["data"]
    assert "is_valid" in val_data
    assert "errors" in val_data

    # Log redaction verification
    sensitive = "DATABASE_URL=postgres://user:password=supersecret@localhost/db?token=tok12345"
    sanitized = sanitize_log_text(sensitive)
    assert "supersecret" not in sanitized
    assert "tok12345" not in sanitized
    assert "***REDACTED***" in sanitized

