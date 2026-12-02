"""
Phase 2 Regression Tests: Universal Code Validation Engine & Quality Gate.

Covers:
  - Undefined JSX identifiers & components
  - Unresolved template placeholders
  - Missing relative imports
  - Invalid JSX / JavaScript syntax
  - Invalid Python syntax & missing backend modules / entry points
  - Critical validation failure preventing generation completion
  - Backend test failure preventing false success
  - Successful generation passing the quality gate
  - AutoFixer repairing an error and validation passing afterward
  - AutoFixer reaching its maximum retry limit
"""
from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from app.generation.auto_fixer import MAX_REPAIR_ATTEMPTS, AutoFixer
from app.generation.error_detector import ErrorDetector
from app.generation.file_manager import file_manager
from app.generation.generator import GenerationJob, GenerationService
from app.generation.project_builder import ProjectBuilder
from app.generation.template_engine import template_engine
from app.generation.validation import code_validator
from app.schemas.phase8 import ErrorCategory, PatchProposal


def _minimal_valid_project_files() -> dict[str, str]:
    """Lightweight minimal full-stack fixture (no Ollama or npm install required)."""
    return {
        "README.md": "# Minimal Valid App\n",
        "backend/requirements.txt": "fastapi>=0.115.0\n",
        "backend/app/__init__.py": "",
        "backend/app/core/__init__.py": "",
        "backend/app/core/config.py": "APP_NAME = 'Minimal'\n",
        "backend/app/core/database.py": "DB = {}\n",
        "backend/app/main.py": (
            "from fastapi import FastAPI\n"
            "from app.core.config import APP_NAME\n"
            "app = FastAPI(title=APP_NAME)\n"
        ),
        "frontend/package.json": json.dumps({
            "name": "minimal-app",
            "scripts": {"dev": "vite", "build": "vite build"},
            "dependencies": {"react": "^19.0.0", "react-dom": "^19.0.0"},
            "devDependencies": {"vite": "^6.0.0", "@vitejs/plugin-react": "^4.0.0"},
        }),
        "frontend/index.html": "<!doctype html><html><head><title>Minimal</title></head><body><div id='root'></div></body></html>",
        "frontend/src/main.jsx": (
            "import React from 'react';\n"
            "import ReactDOM from 'react-dom/client';\n"
            "import App from './App';\n"
            "ReactDOM.createRoot(document.getElementById('root')).render(<App />);\n"
        ),
        "frontend/src/App.jsx": (
            "import { useState } from 'react';\n"
            "export default function App() {\n"
            "  const [count, setCount] = useState(0);\n"
            "  const items = ['a', 'b'];\n"
            "  return (\n"
            "    <main>\n"
            "      <h1>Hello {count}</h1>\n"
            "      {items.map((item, idx) => <span key={idx}>{item}</span>)}\n"
            "    </main>\n"
            "  );\n"
            "}\n"
        ),
    }


def test_valid_minimal_project_passes_validation():
    files = _minimal_valid_project_files()
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is True, f"Expected valid, got errors: {res.errors}"
    assert res.frontend_errors == []
    assert res.backend_errors == []


def test_detects_undefined_jsx_identifier():
    files = _minimal_valid_project_files()
    files["frontend/src/App.jsx"] = (
        "export default function App() {\n"
        "  return <footer>© 2026 {undeclaredVar}.</footer>;\n"
        "}\n"
    )
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("undeclaredVar" in e for e in res.frontend_errors)


def test_detects_undefined_jsx_component():
    files = _minimal_valid_project_files()
    files["frontend/src/App.jsx"] = (
        "export default function App() {\n"
        "  return <MissingWidget />;\n"
        "}\n"
    )
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("MissingWidget" in e for e in res.frontend_errors)


def test_detects_unresolved_template_placeholder():
    files = _minimal_valid_project_files()
    files["frontend/src/App.jsx"] = (
        "export default function App() {\n"
        "  return <footer>{project_name}</footer>;\n"
        "}\n"
    )
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("project_name" in e for e in res.frontend_errors)


def test_detects_missing_relative_import():
    files = _minimal_valid_project_files()
    files["frontend/src/App.jsx"] = (
        "import Navbar from './components/Navbar';\n"
        "export default function App() {\n"
        "  return <Navbar />;\n"
        "}\n"
    )
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("./components/Navbar" in e for e in res.frontend_errors)


def test_detects_invalid_jsx_syntax():
    files = _minimal_valid_project_files()
    files["frontend/src/App.jsx"] = (
        "export default function App() {\n"
        "  return <div><span></div>;\n"
        "}\n"
    )
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert len(res.frontend_errors) >= 1


def test_detects_invalid_package_json_scripts_and_deps():
    files = _minimal_valid_project_files()
    files["frontend/package.json"] = json.dumps({"name": "broken-pkg", "scripts": {}, "dependencies": {}})
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("build" in e for e in res.frontend_errors)
    assert any("react" in e for e in res.frontend_errors)


def test_detects_invalid_python_syntax_with_file_and_line():
    files = _minimal_valid_project_files()
    files["backend/app/main.py"] = "from fastapi import FastAPI\ndef broken(:\n    pass\n"
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("backend/app/main.py" in e and "line 2" in e for e in res.backend_errors)


def test_detects_missing_backend_local_module_and_entry_point():
    files = _minimal_valid_project_files()
    files["backend/app/main.py"] = (
        "from fastapi import FastAPI\n"
        "from app.routes import missing_router\n"
        "# missing app assignment intentionally\n"
    )
    res = code_validator.validate_generated_files(files)
    assert res.is_valid is False
    assert any("app.routes" in e for e in res.backend_errors)
    assert any("FastAPI 'app' instance" in e for e in res.backend_errors)


def test_quality_gate_prevents_completion_on_critical_validation_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(file_manager, "workspace_root", tmp_path)
    broken_files = _minimal_valid_project_files()
    broken_files["frontend/src/App.jsx"] = "export default function App() { return <div>{project_name}</div>; }\n"

    builder = ProjectBuilder()
    with patch.object(template_engine, "get_project_files", return_value=broken_files):
        with pytest.raises(ValueError, match="Code validation failed"):
            builder.build_project(
                project_plan={"project_name": "Broken Gate App", "category": "Portfolio"},
                on_stage_change=lambda *_: None,
                on_log=lambda *_: None,
            )


def test_quality_gate_prevents_false_success_on_backend_test_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(file_manager, "workspace_root", tmp_path)
    valid_files = _minimal_valid_project_files()

    builder = ProjectBuilder()
    service = GenerationService()
    job = GenerationJob("gen-testfail", "proj-1", {"project_name": "Failing Tests App", "category": "Portfolio"})

    with (
        patch.object(template_engine, "get_project_files", return_value=valid_files),
        patch(
            "app.generation.project_builder.test_runner.run_backend_tests",
            return_value={"success": False, "message": "1/2 passed", "failures": ["Health check failed (status: 500)"]},
        ),
    ):
        service._run_job_worker(job)

    assert job.status == "failed"
    assert job.error is not None
    assert "Health check failed" in job.error


def test_quality_gate_passes_on_valid_generation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr(file_manager, "workspace_root", tmp_path)
    valid_files = _minimal_valid_project_files()

    service = GenerationService()
    job = GenerationJob("gen-testpass", "proj-2", {"project_name": "Passing Gate App", "category": "Portfolio"})

    with (
        patch.object(template_engine, "get_project_files", return_value=valid_files),
        patch(
            "app.generation.project_builder.test_runner.run_backend_tests",
            return_value={"success": True, "message": "2/2 passed", "passed_tests": 2, "total_tests": 2, "failures": []},
        ),
    ):
        service._run_job_worker(job)

    assert job.status == "completed"
    assert job.progress == 100
    assert job.result is not None
    assert job.result["validation"]["is_valid"] is True
    assert job.result["test_results"]["success"] is True


def test_autofixer_repairs_error_and_revalidates(tmp_path: Path):
    proj_dir = tmp_path / "repair-app"
    for rel, content in _minimal_valid_project_files().items():
        target = proj_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    # Introduce undefined JSX variable
    app_jsx = proj_dir / "frontend" / "src" / "App.jsx"
    app_jsx.write_text("export default function App() {\n  return <div>{brokenVar}</div>;\n}\n", encoding="utf-8")

    detector = ErrorDetector(projects_dir=tmp_path)
    pre = detector.run_full_validation(proj_dir, include_deps=False)
    assert pre["is_valid"] is False
    assert len(pre["frontend_errors"]) >= 1

    fixer = AutoFixer(projects_dir=tmp_path)
    fixed_jsx = "export default function App() {\n  const brokenVar = 'Fixed';\n  return <div>{brokenVar}</div>;\n}\n"
    proposal = PatchProposal(
        error_id=pre["errors"][0]["error_id"],
        explanation="Define brokenVar",
        file_to_modify="frontend/src/App.jsx",
        proposed_changes=fixed_jsx,
        reason="Resolves undefined JSX identifier",
        potential_impact="None",
    )

    from app.generation.log_manager import LogManager
    isolated_log_mgr = LogManager(projects_dir=tmp_path)

    with (
        patch.object(fixer, "generate_ai_patch_proposal", return_value=proposal),
        patch("app.generation.auto_fixer.error_detector", detector),
        patch("app.generation.auto_fixer.log_manager", isolated_log_mgr),
    ):
        repair_res = fixer.attempt_bounded_repairs(
            proj_dir, max_attempts=MAX_REPAIR_ATTEMPTS, allow_ai=True, include_deps=False
        )

    assert repair_res["is_valid"] is True
    assert repair_res["attempts_performed"] == 1
    assert repair_res["validation"]["is_valid"] is True


def test_autofixer_respects_max_retry_limit(tmp_path: Path):
    proj_dir = tmp_path / "retry-limit-app"
    for rel, content in _minimal_valid_project_files().items():
        target = proj_dir / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    # Deliberately broken Python file
    main_py = proj_dir / "backend" / "app" / "main.py"
    main_py.write_text("def broken(:\n    pass\n", encoding="utf-8")

    fixer = AutoFixer(projects_dir=tmp_path)

    # Apply MAX_REPAIR_ATTEMPTS broken patches to hit the cap
    for i in range(MAX_REPAIR_ATTEMPTS):
        p = PatchProposal(
            error_id=f"err_{i}",
            explanation="Still broken",
            file_to_modify="backend/app/main.py",
            proposed_changes="def still_broken(:\n    pass\n",
            reason="Test retry cap",
            potential_impact="None",
        )
        res = fixer.apply_patch(proj_dir, p)
        assert res["success"] is False

    # Next attempt must be blocked by MAX_REPAIR_ATTEMPTS
    blocked = PatchProposal(
        error_id="err_over_limit",
        explanation="Should be blocked",
        file_to_modify="backend/app/main.py",
        proposed_changes="from fastapi import FastAPI\napp = FastAPI()\n",
        reason="Test cap enforcement",
        potential_impact="None",
    )
    blocked_res = fixer.apply_patch(proj_dir, blocked)
    assert blocked_res["success"] is False
    assert blocked_res.get("manual_required") is True
    assert "Maximum auto-repair attempts" in blocked_res.get("error", "")
