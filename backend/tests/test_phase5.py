"""
Phase 5 Tests: Multi-project code generation (Portfolio, CRM, Inventory),
Project type detection, Local Ollama model management, JSON repair heuristics,
and UI/UX validation.
"""
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.generation.project_builder import _detect_project_type
from app.generation.template_engine import template_engine
from app.generation.validation import code_validator
from app.services.llm_analysis_service import _attempt_json_repair
from app.services.ollama_service import ollama_service


def test_project_type_detection_portfolio():
    plan = {
        "project_name": "Alex Developer Portfolio",
        "category": "Portfolio & Personal Websites",
        "original_description": "I want a personal portfolio website with skills, projects showcase, and contact form.",
    }
    assert _detect_project_type(plan) == "portfolio"


def test_project_type_detection_crm():
    plan = {
        "project_name": "SalesPipe CRM",
        "category": "Customer Relationship Management (CRM)",
        "original_description": "Manage client leads, deal pipeline stages, and contact accounts.",
    }
    assert _detect_project_type(plan) == "crm"


def test_project_type_detection_inventory():
    plan = {
        "project_name": "Retail Hub",
        "category": "Inventory Management Systems",
        "original_description": "Track products, stock quantities, warehouse suppliers, and sales orders.",
    }
    assert _detect_project_type(plan) == "inventory"


def test_portfolio_generation_different_structure():
    files = template_engine.get_portfolio_files("Alex Portfolio")
    assert "backend/app/api/routes/projects.py" in files
    assert "backend/app/api/routes/skills.py" in files
    assert "backend/app/api/routes/messages.py" in files
    # Should NOT have inventory specific routes
    assert "backend/app/api/routes/purchases.py" not in files
    assert "backend/app/api/routes/suppliers.py" not in files

    # Must pass syntax validation
    val = code_validator.validate_generated_files(files)
    assert val.is_valid is True
    assert len(val.errors) == 0


def test_crm_generation_different_structure():
    files = template_engine.get_crm_files("ClientFlow CRM")
    assert "backend/app/api/routes/customers.py" in files
    assert "backend/app/api/routes/leads.py" in files
    assert "backend/app/api/routes/deals.py" in files
    # Should NOT have inventory specific routes
    assert "backend/app/api/routes/purchases.py" not in files

    # Must pass syntax validation
    val = code_validator.validate_generated_files(files)
    assert val.is_valid is True
    assert len(val.errors) == 0


def test_template_engine_dispatcher():
    p_files = template_engine.get_project_files("portfolio", "My Portfolio")
    assert "backend/app/api/routes/messages.py" in p_files

    c_files = template_engine.get_project_files("crm", "My CRM")
    assert "backend/app/api/routes/deals.py" in c_files

    i_files = template_engine.get_project_files("inventory", "My Inventory")
    assert "backend/app/api/routes/purchases.py" in i_files


def test_json_repair_heuristics():
    # Trailing comma repair
    broken_trailing = '{"name": "test", "items": [1, 2, ], }'
    repaired = _attempt_json_repair(broken_trailing)
    assert repaired is not None
    assert repaired["name"] == "test"

    # Single quotes repair
    broken_quotes = "{'name': 'test', 'status': 'active'}"
    repaired_q = _attempt_json_repair(broken_quotes)
    assert repaired_q is not None
    assert repaired_q["status"] == "active"

    # Python bools repair
    broken_py = '{"active": True, "count": None}'
    repaired_py = _attempt_json_repair(broken_py)
    assert repaired_py is not None
    assert repaired_py["active"] is True
    assert repaired_py["count"] is None


@pytest.mark.asyncio
async def test_select_model_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post("/api/ai/select-model", json={"model_name": "qwen2.5-coder:1.5b"})
        assert res.status_code == 200
        assert res.json()["data"]["active_model"] == "qwen2.5-coder:1.5b"
        assert ollama_service.active_model == "qwen2.5-coder:1.5b"


@pytest.mark.asyncio
async def test_ai_status_returns_active_model():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/ai/status")
        assert res.status_code == 200
        data = res.json()["data"]
        assert "active_model" in data
        assert "reachable" in data

