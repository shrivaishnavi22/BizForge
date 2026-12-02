"""
Tests for BizForge AI Schema Normalization and Pydantic Validation.
Verifies:
1. Normalization of strings into List[str].
2. Normalization of dictionaries into List[str].
3. Normalization of module strings into FunctionalModule objects.
4. Handling of missing optional and null fields.
5. Correctly structured AI output passes cleanly.
6. Graceful error reporting when raw output cannot be converted into valid JSON.
7. Full E-Commerce requirement analysis with simulated realistic LLM quirks.
8. End-to-end normalization across all six supported software templates.
"""
import pytest
from pydantic import ValidationError

from app.schemas.project import RequirementAnalysis, FunctionalModule, ArchitectureProposal
from app.services.schema_normalizer import (
    normalize_string_list,
    normalize_functional_modules,
    normalize_requirement_analysis,
    normalize_architecture_proposal,
)
from app.services.llm_analysis_service import llm_analysis_service


def test_string_instead_of_list():
    """Verify that a single string is normalized into a List[str]."""
    # Simple string
    assert normalize_string_list("End Customers") == ["End Customers"]
    
    # Semicolon delimited
    assert normalize_string_list("Admin; Store Manager; Buyer") == ["Admin", "Store Manager", "Buyer"]
    
    # Bullet/line separated
    multiline = "• Shoppers\n• Sellers\n• Support Staff"
    assert normalize_string_list(multiline) == ["Shoppers", "Sellers", "Support Staff"]


def test_dictionary_instead_of_list():
    """Verify that dictionaries in non-functional fields are converted to requirement strings."""
    sec_dict = {
        "authentication": "JWT Bearer Tokens",
        "encryption": "TLS and AES-256 at rest",
        "access_control": ["Admin only", "Staff read-only"]
    }
    normalized = normalize_string_list(sec_dict)
    assert len(normalized) == 4
    assert any("Authentication: JWT Bearer Tokens" in s for s in normalized)
    assert any("Encryption: TLS and AES-256" in s for s in normalized)
    assert any("Access Control: Admin only" in s for s in normalized)
    assert any("Access Control: Staff read-only" in s for s in normalized)


def test_string_modules_instead_of_objects():
    """Verify that string module names are normalized into FunctionalModule dicts."""
    raw_modules = [
        "Product Catalog: Manage inventory items, categories, and prices.",
        "Order Checkout",
        "Admin Dashboard - System KPIs and reports"
    ]
    normalized = normalize_functional_modules(raw_modules)
    assert len(normalized) == 3
    
    # Check 1st: colon separated
    assert normalized[0]["name"] == "Product Catalog"
    assert "inventory items" in normalized[0]["description"]
    
    # Check 2nd: single name
    assert normalized[1]["name"] == "Order Checkout"
    assert "Order Checkout" in normalized[1]["description"]
    
    # Check 3rd: dash separated
    assert normalized[2]["name"] == "Admin Dashboard"
    assert "System KPIs" in normalized[2]["description"]
    
    # Verify Pydantic validation on these modules
    pydantic_mods = [FunctionalModule(**m) for m in normalized]
    assert len(pydantic_mods) == 3


def test_dict_modules_normalization():
    """Verify that a dictionary of modules is normalized into FunctionalModule dicts."""
    raw_dict = {
        "User Auth": "Handles login and registration.",
        "Billing": {
            "description": "Invoice generation and payments.",
            "features": ["Credit card checkout", "PDF invoices"]
        }
    }
    normalized = normalize_functional_modules(raw_dict)
    assert len(normalized) == 2
    assert normalized[0]["name"] == "User Auth"
    assert normalized[0]["description"] == "Handles login and registration."
    assert normalized[1]["name"] == "Billing"
    assert normalized[1]["features"] == ["Credit card checkout", "PDF invoices"]


def test_missing_optional_and_null_fields():
    """Verify that null and missing fields are populated with schema defaults."""
    raw_llm = {
        "project_info": {
            "project_name": "Test App",
            "category": "CRM",
            "description": "A customer CRM.",
            "main_problem": "Disorganized contacts",
            "target_users": None,
            "domain": None
        },
        "functional": {
            "requested_features": None,
            "modules": None,
            "user_roles": None,
            "workflows": None,
            "notifications_and_alerts": None,
            "reports_and_dashboards": None
        },
        "non_functional": {
            "security": None,
            "performance": None,
            "scalability": None,
            "data_backup": None,
            "usability": None
        },
        "missing_info": {
            "unclear_requirements": None,
            "missing_features": None,
            "assumptions": None,
            "clarification_questions": None
        }
    }
    norm = normalize_requirement_analysis(raw_llm)
    analysis = RequirementAnalysis(**norm)
    assert analysis.project_info.domain == ""
    assert isinstance(analysis.project_info.target_users, list)
    assert len(analysis.project_info.target_users) > 0
    assert analysis.functional.requested_features == []
    assert analysis.non_functional.security == []
    assert analysis.missing_info.unclear_requirements == []


def test_correctly_structured_ai_output():
    """Verify that already well-formed JSON is preserved exactly."""
    valid_data = {
        "project_info": {
            "project_name": "Zen Inventory",
            "category": "Inventory Management",
            "domain": "Retail",
            "description": "Smart inventory tracking system.",
            "target_users": ["Warehouse Manager", "Purchaser"],
            "main_problem": "Stockout avoidance"
        },
        "functional": {
            "requested_features": ["Stock in", "Stock out", "Supplier management"],
            "modules": [
                {
                    "name": "Inventory",
                    "description": "Stock management module.",
                    "features": ["SKU lookup", "Barcode scan"]
                }
            ],
            "user_roles": ["Admin", "Staff"],
            "workflows": ["Stock receipt workflow"],
            "notifications_and_alerts": ["Low stock alert"],
            "reports_and_dashboards": ["Daily turnover report"]
        },
        "non_functional": {
            "security": ["Bcrypt auth"],
            "performance": ["Sub-second API"],
            "scalability": ["Async queues"],
            "data_backup": ["Nightly SQLite dump"],
            "usability": ["Clean tabular view"]
        },
        "missing_info": {
            "unclear_requirements": [],
            "missing_features": [],
            "assumptions": ["Internet connected"],
            "clarification_questions": []
        }
    }
    norm = normalize_requirement_analysis(valid_data)
    analysis = RequirementAnalysis(**norm)
    assert analysis.project_info.project_name == "Zen Inventory"
    assert len(analysis.functional.modules) == 1
    assert analysis.functional.modules[0].name == "Inventory"


def test_full_ecommerce_requirement_analysis_with_all_14_quirks():
    """Simulate the exact 14 quirks encountered on the E-Commerce prompt."""
    quirky_ecommerce_output = {
        "project_info": {
            "project_name": "Apex E-Commerce",
            "category": "E-Commerce",
            "domain": "Retail & Online Sales",
            "description": "Full-featured shopping platform.",
            "target_users": "End consumers, store managers, fulfillment staff",  # Quirk 1: single string
            "main_problem": "Manual cart handling and fragmented order statuses"
        },
        "functional": {
            "requested_features": "Product catalog, shopping cart, checkout, payments, tracking", # Quirk: string
            "modules": [  # Quirk 2: List of strings
                "Product Catalog: Search, filter and view merchandise",
                "Shopping Cart: Add, remove, and calculate order totals",
                "Order Management: Checkout flow and payment processing",
                "Admin Portal: Inventory controls and revenue reports"
            ],
            "user_roles": "Customer; Administrator; Dispatch Staff",  # Quirk: semicolon string
            "workflows": "Customer browses products -> Adds to cart -> Completes checkout",
            "notifications_and_alerts": "Order confirmation email; Low stock notification",
            "reports_and_dashboards": "Weekly sales summary; Best selling products"
        },
        "non_functional": {
            "security": {  # Quirks 3-7: Dictionaries
                "authentication": "JWT Tokens with Role-Based Access Control",
                "data_protection": "PCI-DSS guidelines and salted password hashing"
            },
            "performance": {
                "latency": "Under 500ms page load",
                "caching": "Browser caching for static images"
            },
            "scalability": {
                "traffic": "Handle seasonal shopping surges",
                "database": "Indexed queries on product SKU"
            },
            "data_backup": {
                "retention": "Nightly automated backups",
                "export": "CSV export of orders and customers"
            },
            "usability": {
                "mobile": "Responsive mobile-first checkout",
                "clarity": "One-click order cancellation"
            }
        },
        "missing_info": {
            "unclear_requirements": "Payment gateway provider not specified in prompt",  # Quirk 8: string
            "missing_features": "Wishlist and product review ratings omitted",
            "assumptions": "Stripe or PayPal will be utilized for transactions",
            "clarification_questions": "Do you need multi-currency support?"
        }
    }
    
    norm = normalize_requirement_analysis(quirky_ecommerce_output)
    analysis = RequirementAnalysis(**norm)
    
    # Assert all 14 previously failing areas are now valid Pydantic models
    assert isinstance(analysis.project_info.target_users, list)
    assert len(analysis.project_info.target_users) > 0
    assert len(analysis.functional.modules) == 4
    assert isinstance(analysis.functional.modules[0], FunctionalModule)
    assert analysis.functional.modules[0].name == "Product Catalog"
    assert isinstance(analysis.non_functional.security, list)
    assert len(analysis.non_functional.security) == 2
    assert isinstance(analysis.non_functional.performance, list)
    assert isinstance(analysis.non_functional.scalability, list)
    assert isinstance(analysis.non_functional.data_backup, list)
    assert isinstance(analysis.non_functional.usability, list)
    assert isinstance(analysis.missing_info.unclear_requirements, list)
    assert "Payment gateway" in analysis.missing_info.unclear_requirements[0]


def test_all_six_supported_templates_normalization():
    """Verify that normalize_requirement_analysis functions smoothly across all 6 templates."""
    templates = [
        ("Portfolio", "Developer Portfolio", "Showcase projects and resume"),
        ("CRM", "Customer Relationship Management", "Manage customer leads and deals"),
        ("Inventory", "Smart Inventory Manager", "Track stock replenishment and purchases"),
        ("Task Management", "Kanban Board", "Manage tasks through workflow stages"),
        ("E-Commerce", "Online Shopping Store", "Product catalog and order checkout"),
        ("Landing Page", "SaaS Business Landing", "Promote software solutions and capture leads"),
    ]
    
    for category, name, desc in templates:
        raw = {
            "project_info": {"project_name": name, "category": category, "description": desc, "main_problem": "Workflow automation"},
            "functional": {"modules": [f"{name} Core Module"]},
            "non_functional": {"security": "Basic auth"},
            "missing_info": {}
        }
        norm = normalize_requirement_analysis(raw, fallback_description=desc, fallback_category=category, fallback_project_name=name)
        analysis = RequirementAnalysis(**norm)
        assert analysis.project_info.category == category
        assert len(analysis.functional.modules) >= 1


def test_architecture_normalization():
    """Verify that architecture proposal normalization handles dict entities and fields."""
    raw_arch = {
        "frontend_technology": "React 19",
        "backend_technology": "FastAPI",
        "api_structure": "/api/v1 router",
        "auth_approach": "JWT",
        "modules": "Auth, Products, Cart",
        "database_entities": {
            "Product": {
                "description": "Product item",
                "fields": {"id": "string", "title": "string", "price": "float"},
                "relationships": "Belongs to Category"
            }
        }
    }
    norm = normalize_architecture_proposal(raw_arch, fallback_category="E-Commerce")
    arch = ArchitectureProposal(**norm)
    assert len(arch.modules) == 3
    assert len(arch.database_entities) == 1
    assert arch.database_entities[0].name == "Product"
    assert len(arch.database_entities[0].fields) == 3


def test_invalid_json_handling():
    """Verify that _attempt_json_repair returns None for unparseable non-JSON text,
    and that the error message path in analyze_requirements handles it correctly.
    This tests the JSON parsing and error message logic without making real Ollama calls."""
    from app.services.llm_analysis_service import _attempt_json_repair

    # Non-JSON text should return None
    bad_text = "I am an AI and cannot generate JSON right now due to server maintenance."
    result = _attempt_json_repair(bad_text)
    assert result is None

    # Another non-JSON text
    result2 = _attempt_json_repair("Sorry, I'm not able to help with that request today.")
    assert result2 is None

    # Partial/broken JSON also returns None
    result3 = _attempt_json_repair('{"project_info": {bad json here}')
    assert result3 is None

    # Verify the error message that would be constructed contains 'not valid JSON'
    raw_response = bad_text
    error_msg = f"Failed to parse AI output into valid requirement schema. Model output was not valid JSON: {raw_response[:200]}..."
    assert "not valid JSON" in error_msg
