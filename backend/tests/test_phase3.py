"""
Phase 3 Tests: Code Generation Engine, Workspace Isolation,
Validation, Automated Backend Tests, and ZIP Packaging.
"""
import io
import time
import zipfile
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.validation import code_validator
from app.generation.template_engine import template_engine
from app.generation.test_runner import test_runner
from app.generation.generator import generation_service
from app.services.storage_service import storage_service
from app.schemas.project import ProjectPlan, RequirementAnalysis, ProjectInfo, FunctionalRequirements, ArchitectureProposal


@pytest.fixture(autouse=True)
def setup_test_approved_project():
    """Ensure an approved test project exists in storage."""
    plan = ProjectPlan(
        id="test-p3-approved",
        project_name="Smart Inventory Manager",
        category="Inventory Management Systems",
        original_description="Retail inventory system with stock updates and sales.",
        analysis=RequirementAnalysis(
            project_info=ProjectInfo(
                project_name="Smart Inventory Manager",
                category="Inventory Management Systems",
                domain="Retail",
                description="Inventory system",
                main_problem="Stock tracking"
            ),
            functional=FunctionalRequirements(requested_features=["Stock alerts"]),
            non_functional={"security": ["JWT"]},
            missing_info={"unclear_requirements": []}
        ),
        architecture=ArchitectureProposal(
            frontend_technology="React 19 + Vite + Tailwind CSS",
            backend_technology="Python 3.13 + FastAPI",
            database_recommendation="MongoDB",
            ai_integration="Local LLM via Ollama API",
            api_structure="/api/v1/products, /api/v1/sales",
            auth_approach="JWT + RBAC"
        ),
        approval_status="approved",
    )
    storage_service.save_project(plan)
    yield
    storage_service.delete_project("test-p3-approved")


def test_sanitize_project_name():
    assert sanitize_project_name("Smart Inventory Manager!") == "Smart-Inventory-Manager"
    assert sanitize_project_name("Test @#$ App 2026") == "Test-App-2026"


def test_path_traversal_prevention():
    with pytest.raises(ValueError):
        file_manager.write_file("SafeProj", "../../outside.txt", "malicious content")


def test_code_validation_catches_syntax_error():
    valid_py = "def hello():\n    return 'world'\n"
    assert len(code_validator.validate_python_code(valid_py)) == 0

    invalid_py = "def broken(:\n    return\n"
    errs = code_validator.validate_python_code(invalid_py)
    assert len(errs) > 0
    assert "Syntax Error" in errs[0]


def test_template_engine_completeness():
    files = template_engine.get_inventory_manager_files("Smart Inventory Manager")
    assert "backend/app/main.py" in files
    assert "backend/app/core/database.py" in files
    assert "backend/app/api/routes/products.py" in files
    assert "backend/app/api/routes/purchases.py" in files
    assert "backend/app/api/routes/sales.py" in files
    assert "frontend/src/App.jsx" in files
    assert "frontend/src/pages/DashboardPage.jsx" in files
    assert "README.md" in files

    # All generated python and json files must pass syntax validation
    val_res = code_validator.validate_generated_files(files)
    assert val_res.is_valid is True
    assert len(val_res.errors) == 0


@pytest.mark.asyncio
async def test_generation_workflow_end_to_end():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Start generation
        start_res = await client.post("/api/generation/start", json={"project_id": "test-p3-approved"})
        assert start_res.status_code == 202
        job_data = start_res.json()["data"]
        job_id = job_data["job_id"]
        assert job_id.startswith("gen-")

        # 2. Wait for background worker to complete
        for _ in range(30):
            time.sleep(0.3)
            status_res = await client.get(f"/api/generation/{job_id}/status")
            assert status_res.status_code == 200
            current_status = status_res.json()["data"]["status"]
            if current_status in ["completed", "failed"]:
                break

        assert current_status == "completed"
        assert status_res.json()["data"]["progress"] == 100

        # 3. Check logs endpoint
        logs_res = await client.get(f"/api/generation/{job_id}/logs")
        assert logs_res.status_code == 200
        logs = logs_res.json()["data"]
        assert len(logs) > 5
        assert any("Stage 1/7" in l["message"] for l in logs)
        assert any("Stage 7/7" in l["message"] for l in logs)

        # 4. Check files endpoint
        files_res = await client.get(f"/api/generation/{job_id}/files")
        assert files_res.status_code == 200
        file_data = files_res.json()["data"]
        assert file_data["total_files"] >= 15
        assert "tree" in file_data

        # 5. Check generated projects list
        list_res = await client.get("/api/generated-projects")
        assert list_res.status_code == 200
        projs = list_res.json()["data"]
        assert any(p["slug"] == "Smart-Inventory-Manager" for p in projs)

        # 6. Check specific file content
        file_res = await client.get("/api/generated-projects/Smart-Inventory-Manager/file?path=README.md")
        assert file_res.status_code == 200
        assert "Smart Inventory Manager" in file_res.json()["data"]["content"]

        # 7. Check ZIP download
        zip_res = await client.get("/api/generated-projects/Smart-Inventory-Manager/download")
        assert zip_res.status_code == 200
        assert zip_res.headers["content-type"] == "application/zip"

        # Verify ZIP archive structure
        zip_bytes = io.BytesIO(zip_res.content)
        with zipfile.ZipFile(zip_bytes, "r") as zf:
            namelist = zf.namelist()
            assert any("backend/app/main.py" in name for name in namelist)
            assert any("frontend/src/App.jsx" in name for name in namelist)
            assert any("README.md" in name for name in namelist)


def test_project_exists():
    assert file_manager.project_exists("Smart-Inventory-Manager") is True
    assert file_manager.project_exists("NonExistentProject123") is False


@pytest.mark.asyncio
async def test_launch_and_stop_endpoints():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Launch via generation route
        launch_res = await client.post("/api/generation/Smart-Inventory-Manager/launch", json={"port": 8010})
        assert launch_res.status_code == 200
        data = launch_res.json()["data"]
        assert data["success"] is True
        assert data["port"] >= 8010

        # Check app-status
        status_res = await client.get("/api/generation/Smart-Inventory-Manager/app-status")
        assert status_res.status_code == 200
        assert status_res.json()["data"]["running"] is True

        # Stop via generation route
        stop_res = await client.post("/api/generation/Smart-Inventory-Manager/stop")
        assert stop_res.status_code == 200
        assert stop_res.json()["data"]["success"] is True

