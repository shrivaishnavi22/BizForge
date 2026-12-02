"""
Universal Dynamic Website Generation Tests (12 Distinct Business Domains).

Verifies that BizForge AI is no longer restricted to 6 predefined templates and
can classify, blueprint, generate, validate, and backend-test 12+ diverse
business websites without silently falling back to Inventory.
"""
import pytest
from pathlib import Path
import shutil

from app.generation.classifier import project_classifier
from app.generation.dynamic_generator import build_blueprint, generate_project_files
from app.generation.validation import code_validator
from app.generation.test_runner import test_runner
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.project_builder import project_builder


TWELVE_DOMAIN_PROMPTS = [
    (
        "Bella Vista Bistro",
        "Build a restaurant website with digital menu, online food ordering, cart, table reservations, and admin dashboard.",
        "menu_items",
        True,
    ),
    (
        "St. Jude Medical Center",
        "Build a hospital management website with departments, doctors directory, patient appointment booking, and ward overview.",
        "doctors",
        False,
    ),
    (
        "Oakridge Academy",
        "Build a school website with academics, admissions inquiry form, faculty directory, campus events, and contact page.",
        "programs",
        False,
    ),
    (
        "Azure Bay Resort",
        "Build a hotel booking website with room types, availability, nightly pricing, guest reservations, and amenities.",
        "rooms",
        False,
    ),
    (
        "IronPulse Fitness",
        "Build a gym management website with fitness classes, personal trainers, membership plans, and trial booking.",
        "classes",
        False,
    ),
    (
        "Skyline Realty",
        "Build a real estate website with property listings, sale and rent filters, viewing requests, and agent contact.",
        "properties",
        False,
    ),
    (
        "Wanderlust Tours",
        "Build a travel agency website with curated tour packages, destination search, trip booking, and custom itinerary requests.",
        "packages",
        True,
    ),
    (
        "Apex Events Co",
        "Build an event management website with upcoming conferences, ticket ordering, venue booking, and inquiry form.",
        "events",
        True,
    ),
    (
        "Lumiere Beauty Studio",
        "Build a salon and spa website with hair and skincare services, pricing, and appointment booking.",
        "services",
        False,
    ),
    (
        "SkillForge Learning",
        "Build an online learning platform with courses, curriculum tracks, student admissions, and campus events.",
        "programs",
        False,
    ),
    (
        "MetricFlow SaaS",
        "Build a SaaS product website with subscription plans, platform capabilities, and live demo booking.",
        "plans",
        False,
    ),
    (
        "Atelier Aura Interiors",
        "Build a custom interior design studio website showcasing design packages, consultations, and client project inquiries.",
        "offerings",
        False,
    ),
]


@pytest.mark.parametrize("name,prompt,expected_entity,expected_cart", TWELVE_DOMAIN_PROMPTS)
def test_twelve_domains_classification_and_blueprint(name, prompt, expected_entity, expected_cart):
    plan = {
        "project_name": name,
        "category": "",
        "original_description": prompt,
        "analysis": {"functional": {"modules": [], "requested_features": []}},
    }
    cls = project_classifier.classify(plan)
    assert cls.is_supported is True, f"{name} should be supported; got: {cls.reason}"
    assert cls.project_type == "custom", f"{name} should route to 'custom', not {cls.project_type}"
    assert cls.generation_mode == "dynamic"

    bp = build_blueprint(name, plan)
    assert bp.business_name == name
    entity_keys = [e.key for e in bp.entities]
    assert expected_entity in entity_keys, f"{name} expected entity '{expected_entity}', got {entity_keys}"
    assert bp.has_cart is expected_cart

    files = generate_project_files(name, plan)
    assert "backend/app/main.py" in files
    assert "backend/app/api/routes/records.py" in files
    assert "frontend/src/App.jsx" in files
    assert "frontend/package.json" in files

    val = code_validator.validate_generated_files(files)
    assert val.is_valid is True, f"{name} validation errors: {val.errors}"


def test_full_end_to_end_restaurant_generation_and_backend_tests():
    """Verify full ProjectBuilder pipeline + live FastAPI CRUD & inquiry persistence for a Restaurant."""
    name = "Test Universal Bistro"
    slug = sanitize_project_name(name)
    # Ensure clean workspace
    proj_dir = file_manager.get_project_dir(slug)
    if proj_dir.exists():
        shutil.rmtree(proj_dir, ignore_errors=True)

    plan = {
        "project_name": name,
        "category": "Restaurant",
        "original_description": "Build a restaurant website with menu, online food ordering, cart, table reservations, and admin dashboard.",
        "analysis": {
            "project_info": {
                "project_name": name,
                "category": "Restaurant",
                "domain": "Restaurant & Food Service",
                "description": "Modern bistro with digital menu, online ordering, and table reservations.",
                "target_users": ["Diners", "Restaurant Manager"],
                "main_problem": "Online ordering and table booking",
            },
            "functional": {
                "requested_features": ["Digital Menu", "Online Ordering Cart", "Table Reservations"],
                "modules": [
                    {"name": "Menu", "description": "Browse dishes by category", "features": ["Mains", "Starters"]},
                    {"name": "Reservations", "description": "Book dining tables", "features": ["Date Picker"]},
                ],
            },
        },
    }

    try:
        result = project_builder.build_project(plan, lambda *_: None, lambda *_: None)
        assert result["project_type"] == "custom"
        assert result["test_results"]["success"] is True
        built_dir = Path(result["directory"])
        assert (built_dir / "frontend" / "src" / "App.jsx").exists()
        assert (built_dir / "backend" / "app" / "api" / "routes" / "records.py").exists()
    finally:
        if proj_dir.exists():
            shutil.rmtree(proj_dir, ignore_errors=True)
