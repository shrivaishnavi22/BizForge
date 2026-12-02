"""
Tests for Ollama Requirement Analysis Timeout, Long Prompt Handling, and Inference Options.
Verifies:
1. Configurable timeout settings (default 300s).
2. Hardware optimization parameters (num_predict, num_thread, keep_alive).
3. Timeout exception handling produces HTTP 503 with informative diagnostic suggestion.
4. Complete preservation of long user prompts (>5,000 characters).
5. Successful parsing of genuine Ollama requirement analysis.
"""
import pytest
from unittest.mock import AsyncMock, patch
import httpx
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.services.ollama_service import ollama_service
from app.services.llm_analysis_service import llm_analysis_service
from app.main import app

client = TestClient(app)


def test_ollama_timeout_configuration():
    """Verify that ollama_timeout is configurable and defaults to 300 seconds."""
    settings = get_settings()
    assert settings.ollama_timeout == 300
    assert settings.ollama_num_ctx == 4096
    assert settings.ollama_num_predict == 1536
    assert settings.ollama_keep_alive == "30m"


@pytest.mark.asyncio
async def test_ollama_options_contain_optimization_params():
    """Verify that generate_completion includes num_predict, num_thread, and keep_alive."""
    captured_payload = {}

    async def fake_post(url, json=None):
        nonlocal captured_payload
        captured_payload = json
        mock_resp = AsyncMock()
        mock_resp.status_code = 200
        mock_resp.raise_for_status = lambda: None
        mock_resp.json = lambda: {"response": '{"status": "ok"}'}
        return mock_resp

    with patch.object(ollama_service, "_client") as mock_client_factory:
        mock_client = AsyncMock()
        mock_client.post = fake_post
        mock_client_factory.return_value.__aenter__.return_value = mock_client

        res = await ollama_service.generate_completion(
            prompt="Analyze requirements",
            system_prompt="System",
            model="qwen2.5-coder:1.5b",
        )

        assert res["success"] is True
        assert "options" in captured_payload
        opts = captured_payload["options"]
        assert opts["num_ctx"] == 4096
        assert opts["num_predict"] == 1536
        assert "num_thread" in opts
        assert captured_payload.get("keep_alive") == "30m"


def test_timeout_handling_returns_503_with_clear_reason():
    """Verify that a timeout error returns HTTP 503 with diagnostic suggestion."""
    timeout_err = "AI generation timed out after 300 seconds on local model qwen2.5-coder:1.5b."
    
    with patch.object(
        llm_analysis_service,
        "analyze_requirements",
        new=AsyncMock(return_value=(None, "qwen2.5-coder:1.5b", timeout_err))
    ):
        resp = client.post(
            "/api/projects/analyze",
            json={
                "project_name": "E-Commerce System",
                "category": "E-Commerce",
                "description": "A comprehensive e-commerce platform with customer cart, checkout, payments, inventory, and shipment tracking.",
            },
        )
        assert resp.status_code == 503
        data = resp.json()
        assert "detail" in data
        assert "timed out after 300 seconds" in data["detail"]["reason"]
        assert "OLLAMA_TIMEOUT" in data["detail"]["suggestion"]


@pytest.mark.asyncio
async def test_long_prompt_preserves_full_user_description():
    """Verify that long prompts (5,600+ chars) are preserved without truncation."""
    long_desc = "E-Commerce enterprise platform: " + (
        "Products, inventory, multi-vendor management, shopping cart, payment gateways, "
        "shipping logistics, order tracking, returns, invoice generation, customer reviews, "
        "analytics dashboard, and tax calculations. " * 35
    )
    assert len(long_desc) > 5500

    captured_prompt = None

    async def mock_generate(prompt, **kwargs):
        nonlocal captured_prompt
        captured_prompt = prompt
        return {
            "success": True,
            "response": """{
                "project_info": {
                    "project_name": "MegaStore",
                    "category": "E-Commerce",
                    "domain": "Retail",
                    "description": "Enterprise multi-vendor e-commerce platform.",
                    "target_users": ["Shopper", "Vendor", "Admin"],
                    "main_problem": "Fragmented commerce logistics"
                },
                "functional": {
                    "requested_features": ["Products", "Cart", "Checkout", "Logistics"],
                    "modules": [{"name": "Catalog", "description": "Products", "features": ["Listing", "Search"]}],
                    "user_roles": ["Admin", "Customer"],
                    "workflows": ["Order fulfillment"],
                    "notifications_and_alerts": ["Low stock alert"],
                    "reports_and_dashboards": ["Sales performance"]
                },
                "non_functional": {
                    "security": ["PCI DSS compliance", "JWT auth"],
                    "performance": ["Fast response"],
                    "scalability": ["High throughput"],
                    "data_backup": ["Nightly backups"],
                    "usability": ["Responsive UI"]
                },
                "missing_info": {
                    "unclear_requirements": [],
                    "missing_features": [],
                    "assumptions": [],
                    "clarification_questions": []
                }
            }""",
            "model_used": "qwen2.5-coder:1.5b",
            "error": None,
        }

    with patch.object(ollama_service, "generate_completion", new=mock_generate):
        analysis, model_used, err = await llm_analysis_service.analyze_requirements(
            description=long_desc,
            category="E-Commerce",
            project_name="MegaStore",
        )

        assert err is None
        assert analysis is not None
        assert analysis.project_info.project_name == "MegaStore"
        # Verify the entire long description was passed inside the prompt without truncation
        assert long_desc in captured_prompt


def test_api_analyze_with_successful_response():
    """Verify end-to-end /api/projects/analyze endpoint success and project creation."""
    mock_analysis_json = {
        "project_info": {
            "project_name": "Smart-Market",
            "category": "E-Commerce",
            "domain": "Retail",
            "description": "Full-featured e-commerce system.",
            "target_users": ["Shoppers", "Managers"],
            "main_problem": "Inventory coordination"
        },
        "functional": {
            "requested_features": ["Catalog", "Cart"],
            "modules": [{"name": "Core", "description": "Core module", "features": ["CRUD"]}],
            "user_roles": ["Admin"],
            "workflows": ["Checkout"],
            "notifications_and_alerts": ["Stock warning"],
            "reports_and_dashboards": ["Revenue report"]
        },
        "non_functional": {
            "security": ["JWT"],
            "performance": ["Fast"],
            "scalability": ["Modular"],
            "data_backup": ["Daily"],
            "usability": ["Intuitive"]
        },
        "missing_info": {
            "unclear_requirements": [],
            "missing_features": [],
            "assumptions": [],
            "clarification_questions": []
        }
    }

    async def mock_gen(*args, **kwargs):
        import json
        return {
            "success": True,
            "response": json.dumps(mock_analysis_json),
            "model_used": "qwen2.5-coder:1.5b",
            "error": None,
        }

    with patch.object(ollama_service, "generate_completion", new=mock_gen):
        resp = client.post(
            "/api/projects/analyze",
            json={
                "project_name": "Smart-Market",
                "category": "E-Commerce",
                "description": "A complete e-commerce store with product management and cart.",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "success"
        assert data["data"]["project_name"] == "Smart-Market"
        assert data["data"]["approval_status"] == "analyzed"
