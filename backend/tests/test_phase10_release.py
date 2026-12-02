"""
Phase 10 Release & Production Hardening Integration Tests.
Verifies:
1. Production security validation and environment checks.
2. Single-port static asset serving and SPA routing fallback.
3. Complete template generation across all 6 supported templates:
   - Smart Inventory Manager
   - Developer Portfolio
   - Customer Relationship Management (CRM)
   - Task & Kanban Board
   - E-Commerce Store
   - Business Landing Page
4. Domain identification and template dispatching.
5. Process Manager isolation and port allocation safety.
"""
import os
import pytest
from pathlib import Path
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.generation.template_engine import TemplateEngine, template_engine
from app.generation.templates.portfolio_template import get_portfolio_files
from app.generation.templates.crm_template import get_crm_files
from app.generation.templates.task_template import get_task_files
from app.generation.templates.ecommerce_template import get_ecommerce_files
from app.generation.templates.landing_template import get_landing_files
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.launcher import process_manager
from app.main import app

client = TestClient(app)


def test_production_security_validation():
    """Verify that validate_production_security halts production mode with default credentials."""
    insecure_settings = Settings(
        environment="production",
        jwt_secret_key="bizforge-ai-jwt-secret-key-change-in-production-2026",
        admin_default_password="Admin123!",
    )
    with pytest.raises(ValueError) as excinfo:
        insecure_settings.validate_production_security()
    assert "Insecure production configuration" in str(excinfo.value)
    assert "JWT_SECRET_KEY" in str(excinfo.value)
    assert "ADMIN_DEFAULT_PASSWORD" in str(excinfo.value)

    # Secure production settings should pass without exception
    secure_settings = Settings(
        environment="production",
        jwt_secret_key="a-very-strong-unique-secret-key-for-prod-environment-9988",
        admin_default_password="SuperSecurePassword2026!#",
    )
    secure_settings.validate_production_security()


def test_static_spa_and_api_routing():
    """Verify single-port static serving and non-interference with API routes."""
    # API route returns proper 404 detail, not index.html
    api_res = client.get("/api/nonexistent-route-for-testing")
    assert api_res.status_code == 404

    # Health check works as expected
    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "success"

    # Database health route returns health data
    db_res = client.get("/api/health/db")
    assert db_res.status_code == 200
    assert db_res.json()["data"]["connected"] is True

    # Root route returns 200 (either static index.html or welcome JSON)
    root_res = client.get("/")
    assert root_res.status_code == 200


def test_all_six_templates_file_generation():
    """Verify that all 6 templates produce complete frontend and backend file structures."""
    # 1. Smart Inventory Manager
    inv_files = TemplateEngine.get_inventory_manager_files("Test-Inventory-Manager")
    assert any("main.py" in path for path in inv_files)
    assert any("App.jsx" in path for path in inv_files)
    assert any("database.py" in path for path in inv_files)
    assert len(inv_files) >= 10

    # 2. Portfolio
    port_files = get_portfolio_files("Test-Portfolio", {})
    assert any("main.py" in path for path in port_files)
    assert any("App.jsx" in path for path in port_files)
    assert len(port_files) >= 8

    # 3. CRM
    crm_files = get_crm_files("Test-CRM", {})
    assert any("main.py" in path for path in crm_files)
    assert any("App.jsx" in path for path in crm_files)
    assert len(crm_files) >= 8

    # 4. Task / Kanban
    task_files = get_task_files("Test-Tasks", {})
    assert any("main.py" in path for path in task_files)
    assert any("App.jsx" in path for path in task_files)
    assert len(task_files) >= 8

    # 5. E-Commerce
    ecom_files = get_ecommerce_files("Test-Ecommerce", {})
    assert any("main.py" in path for path in ecom_files)
    assert any("App.jsx" in path for path in ecom_files)
    assert len(ecom_files) >= 8

    # 6. Landing Page
    landing_files = get_landing_files("Test-Landing", {})
    assert any("main.py" in path for path in landing_files)
    assert any("App.jsx" in path for path in landing_files)
    assert len(landing_files) >= 8


def test_template_engine_domain_dispatching():
    """Verify that TemplateEngine.get_project_files correctly dispatches across categories and custom requirements."""
    # Portfolio dispatch
    p_files = TemplateEngine.get_project_files("portfolio", "My-Creative-Portfolio", {})
    assert any("skills" in path.lower() or "portfolio" in content.lower() for path, content in p_files.items())

    # CRM dispatch
    c_files = TemplateEngine.get_project_files("crm", "Apex-CRM", {})
    assert any("lead" in content.lower() or "customer" in content.lower() for path, content in c_files.items())

    # Task dispatch
    t_files = TemplateEngine.get_project_files("tasks", "Agile-Board", {})
    assert any("task" in content.lower() for path, content in t_files.items())

    # E-Commerce dispatch
    e_files = TemplateEngine.get_project_files("ecommerce", "Zen-Store", {})
    assert any("product" in content.lower() or "cart" in content.lower() for path, content in e_files.items())

    # Landing page dispatch
    l_files = TemplateEngine.get_project_files("landing", "SaaS-Landing", {})
    assert any("hero" in content.lower() or "feature" in content.lower() for path, content in l_files.items())

    # Default / fallback to inventory manager
    inv_files = TemplateEngine.get_project_files("unknown_custom_domain", "Default-App", {})
    assert any("inventory" in content.lower() or "products" in content.lower() for path, content in inv_files.items())


def test_file_manager_and_slug_sanitization():
    """Verify project naming sanitization and directory traversal prevention."""
    assert sanitize_project_name("Test Project #1 (v2.0)") == "Test-Project-1-v20"
    assert sanitize_project_name("   Spaces   And---Dashes   ") == "Spaces-And-Dashes"

    # Traversal safety on file operations
    with pytest.raises(ValueError):
        file_manager.write_file("Test-Project", "../../outside.txt", "malicious payload")


def test_process_manager_port_and_status_safety():
    """Verify process manager status reporting and port checking for offline project."""
    status = process_manager.get_status("Non-Existent-App-For-Testing")
    assert status["running"] is False
    assert status["healthy"] is False
    assert status["status"] == "stopped"
