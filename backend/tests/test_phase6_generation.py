"""
Phase 6 Generation Integration Tests.

Tests the full generation pipeline:
  - Project plan creation → generation job → file output → (optional) launch

Run from project root:
    $env:PYTHONPATH="c:\\Users\\Vaishnavi\\OneDrive\\Documents\\BizForge-AI\\backend"
    cd "c:\\Users\\Vaishnavi\\OneDrive\\Documents\\BizForge-AI"
    python -m pytest backend/tests/test_phase6_generation.py -v --tb=short
"""
from __future__ import annotations

import time
import uuid
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Bootstrap sys.path so imports work whether or not the caller sets PYTHONPATH
# ---------------------------------------------------------------------------
import sys

_BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.schemas.project import ProjectPlan
from app.services.storage_service import storage_service
from app.generation.generator import generation_service


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_GENERATED_ROOT = Path(_BACKEND_DIR).parent / "generated_projects"


def _create_approved_project(name: str, category: str, description: str) -> ProjectPlan:
    """Create a ProjectPlan, mark it approved, and persist it."""
    project = ProjectPlan(
        id=str(uuid.uuid4())[:8],
        project_name=name,
        category=category,
        original_description=description,
        approval_status="approved",
    )
    storage_service.save_project(project)
    return project


def _wait_for_generation(job_id: str, timeout: int = 180) -> object:
    """Poll the generation service until the job is done or timeout expires."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        job = generation_service.get_job(job_id)
        if job and job.status in ("completed", "failed"):
            return job
        time.sleep(1)
    return generation_service.get_job(job_id)


def _cleanup(project_id: str) -> None:
    try:
        storage_service.delete_project(project_id)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


class TestPortfolioGeneration:
    """Portfolio template: personal portfolio website."""

    def test_portfolio_pipeline(self):
        project = _create_approved_project(
            "Phase6 Portfolio Test",
            "Personal Portfolio Websites",
            (
                "Create a personal portfolio website with Home, About, Skills, "
                "Projects and Contact pages for a software developer."
            ),
        )
        try:
            job = generation_service.start_generation(project.id)
            assert job is not None, "Generation job was not created"

            final = _wait_for_generation(job.job_id, timeout=180)
            assert final is not None, "Generation job not found after timeout"
            assert final.status == "completed", (
                f"Generation failed (status={final.status}): {getattr(final, 'error', 'unknown error')}"
            )

            slug = final.slug
            assert slug, "Job has no slug after completion"
            proj_dir = _GENERATED_ROOT / slug
            assert proj_dir.exists(), f"Project directory not found: {proj_dir}"
            assert (proj_dir / "backend" / "app" / "main.py").exists(), "backend/app/main.py missing"
            assert (proj_dir / "frontend" / "src" / "App.jsx").exists(), "frontend/src/App.jsx missing"
        finally:
            _cleanup(project.id)


class TestCRMGeneration:
    """CRM template: customer relationship management."""

    def test_crm_pipeline(self):
        project = _create_approved_project(
            "Phase6 CRM Test",
            "Customer Relationship Management (CRM)",
            (
                "Build a CRM system for a small business to manage customers, leads, "
                "follow-up activities, sales opportunities and customer interactions. "
                "Include Admin and Sales Staff roles, customer CRUD, lead status tracking, "
                "follow-up scheduling, sales pipeline and dashboard."
            ),
        )
        try:
            job = generation_service.start_generation(project.id)
            assert job is not None, "Generation job was not created"

            final = _wait_for_generation(job.job_id, timeout=180)
            assert final is not None, "Generation job not found after timeout"
            assert final.status == "completed", (
                f"CRM generation failed (status={final.status}): {getattr(final, 'error', 'unknown error')}"
            )

            slug = final.slug
            proj_dir = _GENERATED_ROOT / slug
            assert proj_dir.exists(), f"Project directory not found: {proj_dir}"
            assert (proj_dir / "backend" / "app" / "main.py").exists(), "backend main.py missing"
            assert (proj_dir / "frontend" / "src" / "App.jsx").exists(), "frontend App.jsx missing"

            # CRM-specific: should have customers or leads route
            routes_dir = proj_dir / "backend" / "app" / "api" / "routes"
            crm_routes = list(routes_dir.glob("customer*.py")) + list(routes_dir.glob("lead*.py"))
            assert crm_routes, f"No customer/lead route files found in {routes_dir}"
        finally:
            _cleanup(project.id)


class TestInventoryGeneration:
    """Inventory template: stock management system."""

    def test_inventory_pipeline(self):
        project = _create_approved_project(
            "Phase6 Inventory Test",
            "Inventory Management Systems",
            (
                "Build an inventory management system for a retail shop to manage products, "
                "suppliers, purchases, sales, stock levels and low-stock alerts. Include Admin "
                "and Staff roles, product CRUD, purchase stock updates, sales stock deductions "
                "and reports."
            ),
        )
        try:
            job = generation_service.start_generation(project.id)
            assert job is not None, "Generation job was not created"

            final = _wait_for_generation(job.job_id, timeout=180)
            assert final is not None, "Generation job not found after timeout"
            assert final.status == "completed", (
                f"Inventory generation failed (status={final.status}): {getattr(final, 'error', 'unknown error')}"
            )

            slug = final.slug
            proj_dir = _GENERATED_ROOT / slug
            assert proj_dir.exists(), f"Project directory not found: {proj_dir}"
            assert (proj_dir / "backend" / "app" / "main.py").exists(), "backend main.py missing"
            assert (proj_dir / "frontend" / "src" / "App.jsx").exists(), "frontend App.jsx missing"

            # Inventory-specific: must have products route
            routes_dir = proj_dir / "backend" / "app" / "api" / "routes"
            assert (routes_dir / "products.py").exists(), f"products.py route not found in {routes_dir}"
        finally:
            _cleanup(project.id)


class TestProcessPersistenceAndLifecycle:
    """Verifies that generated applications can be launched, probed across separate
    ProcessManager instances (cross-process simulation), and cleanly stopped.
    """

    def test_portfolio_launch_persistence_and_stop(self):
        slug = "Alex-Developer-Portfolio"
        if not (_GENERATED_ROOT / slug).exists():
            slug = "Persistence-Test-Portfolio"

        if not (_GENERATED_ROOT / slug).exists():
            pytest.skip(f"No generated portfolio application found in {_GENERATED_ROOT}")

        from app.generation.launcher import process_manager, ProcessManager

        # 1. Launch application
        launch_res = process_manager.launch_backend(slug)
        assert launch_res.get("success"), f"Launch failed: {launch_res.get('error')}"
        be_port = launch_res.get("port")
        be_pid = launch_res.get("pid")
        assert be_port is not None, "Backend port is None"
        assert be_pid is not None, "Backend PID is None"

        try:
            # 2. Check status via current manager (with brief polling for initial readiness)
            status = {}
            for _ in range(15):
                status = process_manager.get_status(slug)
                if status.get("running") and status.get("healthy"):
                    break
                time.sleep(1)
            assert status.get("running") is True
            assert status.get("healthy") is True
            assert status.get("status") == "online"

            # 3. Persistence verification: create an independent ProcessManager instance
            # to simulate reading from disk after parent exit / separate process
            independent_manager = ProcessManager()
            persisted_status = independent_manager.get_status(slug)
            assert persisted_status.get("running") is True
            assert persisted_status.get("healthy") is True
            assert persisted_status.get("port") == be_port
        finally:
            # 4. Stop project cleanly
            stop_res = process_manager.stop_project(slug)
            assert stop_res.get("success") is True

        # 5. Confirm status is stopped
        final_status = process_manager.get_status(slug)
        assert final_status.get("running") is False
        assert final_status.get("status") == "stopped"

