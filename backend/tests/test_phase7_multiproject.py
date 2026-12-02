"""
Phase 7 Test Suite: Multi-Project & Custom Prompt Support for BizForge AI.
Verifies:
1. Seven Prompts Classification and Generation
2. Ambiguous Prompt Handling (preventing misclassifications)
3. Multi-Project Management, CRUD, Search, Filter & Statistics
4. Slug Collision Prevention & Directory Isolation
5. Simultaneous Multi-Project Launch & Process Isolation
""" 
from __future__ import annotations

import time
import uuid
import httpx
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.launcher import process_manager
from app.generation.project_builder import _detect_project_type, project_builder
from app.generation.template_engine import template_engine
from app.generation.validation import code_validator
from app.schemas.project import ProjectPlan, RequirementAnalysis, ProjectInfo, FunctionalRequirements, NonFunctionalRequirements, MissingInformation
from app.services.storage_service import storage_service


# ===========================================================================
# 1. Seven Prompts Classification Tests
# ===========================================================================

class TestSevenPromptsClassification:
    """Verifies that all 7 required prompts are intelligently classified into the correct template."""

    def test_prompt_1_portfolio(self):
        prompt = "Create a developer portfolio website with profile, skills, projects, experience and contact sections."
        res = _detect_project_type({"category": "General Software", "original_description": prompt})
        assert res == "portfolio"
        assert res.type == "portfolio"
        assert "portfolio" in res.reason.lower()

        # Validate template produces valid full-stack files
        files = template_engine.get_project_files("portfolio", "Test Portfolio")
        val = code_validator.validate_generated_files(files)
        assert val.is_valid is True
        assert any("skills" in k for k in files.keys())

    def test_prompt_2_crm(self):
        prompt = "Create a CRM application for managing customers, leads, follow-ups and sales opportunities."
        res = _detect_project_type({"category": "General Software", "original_description": prompt})
        assert res == "crm"
        assert res.type == "crm"

        files = template_engine.get_project_files("crm", "Test CRM")
        val = code_validator.validate_generated_files(files)
        assert val.is_valid is True
        assert any("leads" in k or "deals" in k for k in files.keys())

    def test_prompt_3_inventory(self):
        prompt = "Create an inventory application with products, suppliers, purchases, sales and stock alerts."
        res = _detect_project_type({"category": "General Software", "original_description": prompt})
        assert res == "inventory"
        assert res.type == "inventory"

        files = template_engine.get_project_files("inventory", "Test Inventory")
        val = code_validator.validate_generated_files(files)
        assert val.is_valid is True
        assert any("suppliers" in k for k in files.keys())

    def test_prompt_4_task_management(self):
        prompt = "Create a task management application with projects, task assignments, priorities, deadlines and Kanban boards."
        res = _detect_project_type({"category": "General Software", "original_description": prompt})
        assert res == "tasks"
        assert res.type == "tasks"

        files = template_engine.get_project_files("tasks", "Test Tasks")
        val = code_validator.validate_generated_files(files)
        assert val.is_valid is True
        assert any("tasks" in k for k in files.keys())

    def test_prompt_5_ecommerce(self):
        prompt = "Create an online store with product catalogue, cart, orders and customer management."
        res = _detect_project_type({"category": "General Software", "original_description": prompt})
        assert res == "ecommerce"
        assert res.type == "ecommerce"

        files = template_engine.get_project_files("ecommerce", "Test Store")
        val = code_validator.validate_generated_files(files)
        assert val.is_valid is True
        assert any("catalog" in k or "orders" in k for k in files.keys())

    def test_prompt_6_landing_page(self):
        prompt = "Create a professional landing page for a startup with hero section, features, pricing and contact form."
        res = _detect_project_type({"category": "General Software", "original_description": prompt})
        assert res == "landing"
        assert res.type == "landing"

        files = template_engine.get_project_files("landing", "Test Landing")
        val = code_validator.validate_generated_files(files)
        assert val.is_valid is True
        assert any("inquiries" in k for k in files.keys())

    def test_prompt_7_custom_clinic_appointment(self):
        prompt = "Create a clinic appointment management application with patient registration, doctor schedules, appointment booking and billing."
        res = _detect_project_type({"category": "Healthcare & Clinic Management", "original_description": prompt})
        # Maps to task / appointment-booking workflow as closest compatible match
        assert res == "tasks"
        assert "healthcare" in res.reason.lower() or "clinic" in res.reason.lower() or "appointment" in res.reason.lower()


# ===========================================================================
# 2. Ambiguous Prompt Handling Tests
# ===========================================================================

class TestAmbiguousPromptHandling:
    """Verifies that ambiguous phrases are not misclassified."""

    def test_retail_business_website_not_inventory(self):
        plan = {"original_description": "Retail business website showcasing our store brand, team and services."}
        res = _detect_project_type(plan)
        assert res == "landing", f"Expected landing, got {res}"

    def test_developer_portfolio(self):
        plan = {"original_description": "Developer portfolio showcasing full stack projects and resume."}
        res = _detect_project_type(plan)
        assert res == "portfolio", f"Expected portfolio, got {res}"

    def test_customer_relationship_management(self):
        plan = {"original_description": "Customer relationship management tool for leads and pipeline tracking."}
        res = _detect_project_type(plan)
        assert res == "crm", f"Expected crm, got {res}"

    def test_online_shopping_store(self):
        plan = {"original_description": "Online shopping store with product catalog and checkout."}
        res = _detect_project_type(plan)
        assert res == "ecommerce", f"Expected ecommerce, got {res}"


# ===========================================================================
# 3. Multi-Project Management & Filtering Tests
# ===========================================================================

class TestMultiProjectManagement:
    """Verifies creation of multiple projects, search, category/status filters, and stats."""

    @pytest.mark.asyncio
    async def test_consecutive_project_creation_and_stats(self):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            created_ids = []
            test_prefixes = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon"]
            categories = ["Personal Portfolio Websites", "CRM", "Inventory Management Systems", "Task Management", "E-Commerce"]

            try:
                # 1. Create 5 independent projects consecutively
                for i, prefix in enumerate(test_prefixes):
                    p_id = f"p7test-{prefix.lower()}-{str(uuid.uuid4())[:4]}"
                    plan = ProjectPlan(
                        id=p_id,
                        project_name=f"Phase 7 {prefix} App",
                        category=categories[i],
                        original_description=f"Automated test project for Phase 7 multi-project verification ({prefix}).",
                        approval_status="approved" if i % 2 == 0 else "planned",
                        model_used="qwen2.5-coder:1.5b",
                    )
                    storage_service.save_project(plan)
                    created_ids.append(p_id)

                assert len(created_ids) == 5
                assert len(set(created_ids)) == 5

                # 2. Reopen each project and verify data fidelity
                for p_id in created_ids:
                    res = await client.get(f"/api/projects/{p_id}")
                    assert res.status_code == 200
                    data = res.json()["data"]
                    assert data["id"] == p_id
                    assert "Phase 7" in data["project_name"]
                    assert data["model_used"] == "qwen2.5-coder:1.5b"

                # 3. Search projects by name
                res_search = await client.get("/api/projects?search=Gamma")
                assert res_search.status_code == 200
                gamma_matches = res_search.json()["data"]
                assert any(p["id"] == created_ids[2] for p in gamma_matches)
                assert not any(p["id"] == created_ids[0] for p in gamma_matches)

                # 4. Filter by category
                res_cat = await client.get("/api/projects?category=CRM")
                assert res_cat.status_code == 200
                crm_matches = res_cat.json()["data"]
                assert any(p["id"] == created_ids[1] for p in crm_matches)

                # 5. Filter by status
                res_status = await client.get("/api/projects?status=approved")
                assert res_status.status_code == 200
                approved_matches = res_status.json()["data"]
                assert any(p["id"] == created_ids[0] for p in approved_matches)
                assert not any(p["id"] == created_ids[1] for p in approved_matches)

                # 6. Verify real dashboard stats
                res_stats = await client.get("/api/projects/stats")
                assert res_stats.status_code == 200
                stats_data = res_stats.json()["data"]
                assert stats_data["total"] >= 5
                assert stats_data["approved_count"] >= 3
                assert "by_category" in stats_data
                assert "recent" in stats_data
                assert len(stats_data["recent"]) <= 5

            finally:
                # Cleanup test project plans
                for p_id in created_ids:
                    storage_service.delete_project(p_id)


# ===========================================================================
# 4. Slug Collision Prevention & Directory Isolation Tests
# ===========================================================================

class TestProjectIsolationAndSlugCollision:
    """Verifies that projects with identical names are given isolated folders."""

    def test_slug_collision_prevention(self):
        plan1 = {
            "project_name": "Phase 7 Collision Test",
            "category": "Portfolio",
            "original_description": "First instance of collision test app.",
        }
        res1 = project_builder.build_project(
            project_plan=plan1,
            on_stage_change=lambda *_: None,
            on_log=lambda *_: None,
        )
        slug1 = res1["slug"]
        assert file_manager.project_exists(slug1)

        # Build a second project with the exact same name
        plan2 = {
            "project_name": "Phase 7 Collision Test",
            "category": "Portfolio",
            "original_description": "Second instance of collision test app with same name.",
        }
        res2 = project_builder.build_project(
            project_plan=plan2,
            on_stage_change=lambda *_: None,
            on_log=lambda *_: None,
        )
        slug2 = res2["slug"]
        assert file_manager.project_exists(slug2)

        # Must have distinct directory names (e.g. Phase-7-Collision-Test and Phase-7-Collision-Test-2)
        assert slug1 != slug2, f"Slug collision: both used '{slug1}'"
        assert slug1.startswith("Phase-7-Collision-Test")
        assert slug2.startswith("Phase-7-Collision-Test")
        assert file_manager.get_project_dir(slug1) != file_manager.get_project_dir(slug2)


# ===========================================================================
# 5. Simultaneous Process Isolation Tests
# ===========================================================================

class TestSimultaneousProcessIsolation:
    """Verifies that two generated applications can run simultaneously and remain isolated."""

    def test_simultaneous_launch_and_isolated_stop(self):
        proj1 = "Alex-Developer-Portfolio"
        proj2 = "Smart-Inventory-Manager"

        # Ensure both project folders exist on disk
        assert file_manager.project_exists(proj1), f"Fixture project '{proj1}' not found."
        assert file_manager.project_exists(proj2), f"Fixture project '{proj2}' not found."

        # Stop both first to ensure clean state
        process_manager.stop_project(proj1)
        process_manager.stop_project(proj2)
        time.sleep(1)

        try:
            # 1. Launch Project 1
            res1 = process_manager.launch_backend(proj1, port=8030)
            assert res1.get("success") is True, f"Failed to launch {proj1}: {res1}"
            port1 = res1["port"]
            pid1 = res1["pid"]

            # 2. Launch Project 2 simultaneously
            res2 = process_manager.launch_backend(proj2, port=8040)
            assert res2.get("success") is True, f"Failed to launch {proj2}: {res2}"
            port2 = res2["port"]
            pid2 = res2["pid"]

            # Verify process isolation
            assert pid1 != pid2, f"PIDs must be different: {pid1} vs {pid2}"
            assert port1 != port2, f"Ports must be different: {port1} vs {port2}"

            # 3. Verify both applications respond concurrently via HTTP
            with httpx.Client(timeout=4.0) as client:
                r1 = client.get(f"http://localhost:{port1}/api/health")
                r2 = client.get(f"http://localhost:{port2}/api/health")
                assert r1.status_code == 200, f"Project 1 health check failed: {r1.status_code}"
                assert r2.status_code == 200, f"Project 2 health check failed: {r2.status_code}"

            # 4. Stop Project 1 only
            stop1 = process_manager.stop_project(proj1)
            assert stop1.get("success") is True
            time.sleep(1)

            # Verify Project 1 is stopped
            stat1 = process_manager.get_status(proj1)
            assert stat1.get("running") is False, f"Project 1 should be stopped: {stat1}"

            # Verify Project 2 is STILL RUNNING and responding
            stat2 = process_manager.get_status(proj2)
            assert stat2.get("running") is True, f"Project 2 should still be running: {stat2}"

            with httpx.Client(timeout=4.0) as client:
                r2_after = client.get(f"http://localhost:{port2}/api/health")
                assert r2_after.status_code == 200, f"Project 2 must still respond: {r2_after.status_code}"

        finally:
            # Clean up: stop both projects
            process_manager.stop_project(proj1)
            process_manager.stop_project(proj2)
            time.sleep(1)
