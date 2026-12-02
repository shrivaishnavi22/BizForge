"""
Unit tests for Phase 2 AI Analyzer, Architecture Planner, and Project Management endpoints.
"""
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.services.storage_service import storage_service
from app.services.llm_analysis_service import _extract_json_block, LLMAnalysisService
from app.schemas.project import (
    ProjectPlan,
    RequirementAnalysis,
    ProjectInfo,
    FunctionalRequirements,
    FunctionalModule,
    NonFunctionalRequirements,
    MissingInformation,
    ArchitectureProposal,
    DatabaseEntity,
    EntityField,
)


@pytest.fixture(autouse=True)
def clean_test_project():
    """Ensure test project cleaned up before and after each test."""
    storage_service.delete_project("test-p2-proj")
    storage_service.delete_project("test-p2-delete")
    storage_service.delete_project("test-p2-noarch")
    yield
    storage_service.delete_project("test-p2-proj")
    storage_service.delete_project("test-p2-delete")
    storage_service.delete_project("test-p2-noarch")


@pytest.mark.asyncio
async def test_phase1_health_still_works():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"


@pytest.mark.asyncio
async def test_phase1_ai_status_still_works():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/ai/status")
    assert resp.status_code == 200
    assert resp.json()["status"] == "success"
    assert "reachable" in resp.json()["data"]


@pytest.mark.asyncio
async def test_project_crud_and_approval_workflow():
    # 1. Prepare sample Requirement Analysis
    analysis = RequirementAnalysis(
        project_info=ProjectInfo(
            project_name="Retail Inventory Hub",
            category="Inventory Management Systems",
            domain="Retail",
            description="Manage products, suppliers and stock.",
            target_users=["Warehouse Manager", "Cashier"],
            main_problem="Out of stock tracking issues",
        ),
        functional=FunctionalRequirements(
            requested_features=["Stock alerts", "Supplier records"],
            modules=[
                FunctionalModule(
                    name="Inventory Tracking",
                    description="Tracks SKUs and stock",
                    features=["Adjust stock", "Low stock alerts"],
                )
            ],
            user_roles=["Admin", "Staff"],
            workflows=["Receive stock from supplier", "Deduct stock on sale"],
            notifications_and_alerts=["Low stock threshold warning"],
            reports_and_dashboards=["Daily stock ledger"],
        ),
        non_functional=NonFunctionalRequirements(
            security=["Role-based JWT"],
            performance=["<200ms API response"],
            scalability=["Support 10k SKUs"],
            data_backup=["Daily JSON export"],
            usability=["Keyboard barcode entry support"],
        ),
        missing_info=MissingInformation(
            unclear_requirements=["Does it require multi-warehouse support?"],
            missing_features=["Return handling and barcode printing"],
            assumptions=["Single store location initially"],
            clarification_questions=["What barcode scanner formats are used?"],
        ),
    )

    # 2. Prepare sample Architecture
    architecture = ArchitectureProposal(
        frontend_technology="React + Vite + Tailwind CSS",
        backend_technology="Python + FastAPI",
        database_recommendation="MongoDB",
        ai_integration="Local LLM via Ollama",
        api_structure="/api/v1/inventory, /api/v1/suppliers",
        auth_approach="JWT + RBAC",
        modules=["InventoryModule", "AuthModule"],
        suggested_folder_structure=["backend/app/api", "frontend/src/pages"],
        database_entities=[
            DatabaseEntity(
                name="Product",
                description="Stores SKU and quantity",
                fields=[
                    EntityField(name="id", field_type="string", required=True),
                    EntityField(name="sku", field_type="string", required=True),
                    EntityField(name="stock", field_type="int", required=True),
                ],
                relationships=["Belongs to Supplier"],
            )
        ],
        development_considerations=["Add index on SKU"],
    )

    # 3. Create project in storage
    plan = ProjectPlan(
        id="test-p2-proj",
        project_name="Retail Inventory Hub",
        category="Inventory Management Systems",
        original_description="Retail inventory system with stock alerts.",
        analysis=analysis,
        architecture=architecture,
        approval_status="planned",
    )
    storage_service.save_project(plan)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 4. GET /api/projects
        list_resp = await client.get("/api/projects")
        assert list_resp.status_code == 200
        projects = list_resp.json()["data"]
        assert any(p["id"] == "test-p2-proj" for p in projects)

        # 5. GET /api/projects/{id}
        get_resp = await client.get("/api/projects/test-p2-proj")
        assert get_resp.status_code == 200
        data = get_resp.json()["data"]
        assert data["project_name"] == "Retail Inventory Hub"
        assert data["approval_status"] == "planned"

        # 6. PUT /api/projects/{id} update
        put_resp = await client.put(
            "/api/projects/test-p2-proj",
            json={"project_name": "Retail Inventory Hub v2"},
        )
        assert put_resp.status_code == 200
        assert put_resp.json()["data"]["project_name"] == "Retail Inventory Hub v2"

        # 7. POST /api/projects/{id}/approve
        approve_resp = await client.post(
            "/api/projects/test-p2-proj/approve",
            json={"notes": "Approved by client for Phase 3 generation"},
        )
        assert approve_resp.status_code == 200
        assert approve_resp.json()["data"]["approval_status"] == "approved"


@pytest.mark.asyncio
async def test_project_delete_endpoint():
    plan = ProjectPlan(
        id="test-p2-delete",
        project_name="To Be Deleted",
        category="Custom",
        original_description="A temporary project description.",
    )
    storage_service.save_project(plan)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        del_resp = await client.delete("/api/projects/test-p2-delete")
        assert del_resp.status_code == 200
        assert del_resp.json()["status"] == "success"

        # Confirm 404 after delete
        get_resp = await client.get("/api/projects/test-p2-delete")
        assert get_resp.status_code == 404


@pytest.mark.asyncio
async def test_approve_without_architecture_fails():
    plan = ProjectPlan(
        id="test-p2-noarch",
        project_name="Unfinished Plan",
        category="CRM",
        original_description="Incomplete requirements description.",
        analysis=None,
        architecture=None,
    )
    storage_service.save_project(plan)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/projects/test-p2-noarch/approve", json={})
        assert resp.status_code == 400
        assert "Cannot approve" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_get_nonexistent_project_returns_404():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/projects/non-existent-id-999")
        assert resp.status_code == 404


@pytest.mark.asyncio
async def test_analyze_validation_rejects_short_description():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/projects/analyze",
            json={"project_name": "Test", "description": "Too short"},
        )
        # Pydantic min_length=10 returns HTTP 422 Unprocessable Entity
        assert resp.status_code == 422


@pytest.mark.asyncio
async def test_analyze_endpoint_graceful_ollama_offline(monkeypatch):
    from app.services.llm_analysis_service import llm_analysis_service

    async def mock_offline(*args, **kwargs):
        return None, None, "Cannot connect to Ollama. Ensure Ollama desktop is running."

    monkeypatch.setattr(llm_analysis_service, "analyze_requirements", mock_offline)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(
            "/api/projects/analyze",
            json={
                "project_name": "Test Offline App",
                "category": "CRM",
                "description": "A CRM system managing customer contacts and sales pipelines.",
            },
        )
    # When Ollama is offline, must return 503 with clear explanation, never a fake success
    assert resp.status_code == 503
    err = resp.json()["detail"]
    assert "AI Requirement Analysis failed" in err["message"]
    assert "Ollama" in err["suggestion"]


def test_json_extraction_helper():
    raw_fenced = "```json\n{\"project_info\": {\"name\": \"Test\"}}\n```"
    assert _extract_json_block(raw_fenced) == '{"project_info": {"name": "Test"}}'

    raw_unfenced = '{"project_info": {"name": "Test"}}'
    assert _extract_json_block(raw_unfenced) == '{"project_info": {"name": "Test"}}'
