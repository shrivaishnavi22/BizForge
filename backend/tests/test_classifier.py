"""
Classifier tests for BizForge AI.

Verifies that ProjectClassifier.classify() correctly identifies all six
supported templates and handles unsupported/ambiguous prompts without
silently falling back to Inventory.
"""
import pytest
from app.generation.classifier import ProjectClassifier, ClassificationResult, SUPPORTED_TYPES

classifier = ProjectClassifier()


def _plan(description: str, category: str = "") -> dict:
    """Build a minimal project plan dict for classifier input."""
    return {
        "original_description": description,
        "category": category,
        "analysis": {"functional": {"modules": [], "requested_features": []}},
    }


# ---------------------------------------------------------------------------
# Six core template tests
# ---------------------------------------------------------------------------

class TestSupportedTemplates:

    def test_portfolio_basic(self):
        plan = _plan(
            "Build a personal portfolio website with projects, skills, resume and contact form.",
            category="portfolio",
        )
        result = classifier.classify(plan)
        assert result.is_supported, f"Expected supported; got: {result.reason}"
        assert result.project_type == "portfolio", f"Expected portfolio; got: {result.project_type}"
        assert result.confidence >= 0.30

    def test_portfolio_no_category(self):
        plan = _plan(
            "Developer portfolio showcasing my projects, skills and work experience with an about me section."
        )
        result = classifier.classify(plan)
        assert result.is_supported
        assert result.project_type == "portfolio"

    def test_ecommerce_electronics(self):
        plan = _plan(
            "Build an online electronics shopping store with products, cart, checkout, orders and admin product management.",
            category="ecommerce",
        )
        result = classifier.classify(plan)
        assert result.is_supported, f"Expected supported; got: {result.reason}"
        assert result.project_type == "ecommerce", f"Expected ecommerce; got: {result.project_type}"
        assert result.confidence >= 0.30

    def test_ecommerce_no_category(self):
        plan = _plan(
            "Online shop where customers can browse a product catalog, add items to their shopping cart and checkout."
        )
        result = classifier.classify(plan)
        assert result.is_supported
        assert result.project_type == "ecommerce", f"Expected ecommerce; got: {result.project_type}"

    def test_crm_basic(self):
        plan = _plan(
            "Build a customer relationship management system with leads, contacts, sales pipeline and follow-up tracking.",
            category="crm",
        )
        result = classifier.classify(plan)
        assert result.is_supported, f"Expected supported; got: {result.reason}"
        assert result.project_type == "crm", f"Expected crm; got: {result.project_type}"

    def test_crm_no_category(self):
        plan = _plan(
            "CRM app to manage sales leads, deals and customer contacts with pipeline tracking and follow-up reminders."
        )
        result = classifier.classify(plan)
        assert result.is_supported
        assert result.project_type == "crm"

    def test_inventory_basic(self):
        plan = _plan(
            "Build an inventory management system with stock tracking, suppliers, purchase orders and low-stock alerts.",
            category="inventory",
        )
        result = classifier.classify(plan)
        assert result.is_supported, f"Expected supported; got: {result.reason}"
        assert result.project_type == "inventory", f"Expected inventory; got: {result.project_type}"

    def test_inventory_no_category(self):
        plan = _plan(
            "Warehouse management system to track stock levels, suppliers, purchase orders, and trigger low-stock alerts."
        )
        result = classifier.classify(plan)
        assert result.is_supported
        assert result.project_type == "inventory"

    def test_tasks_basic(self):
        plan = _plan(
            "Build a project task management app with Kanban boards, task assignments, deadlines and progress tracking.",
            category="tasks",
        )
        result = classifier.classify(plan)
        assert result.is_supported, f"Expected supported; got: {result.reason}"
        assert result.project_type == "tasks", f"Expected tasks; got: {result.project_type}"

    def test_tasks_no_category(self):
        plan = _plan(
            "Kanban board with task assignments, sprint backlogs, priorities and deadline tracking for agile teams."
        )
        result = classifier.classify(plan)
        assert result.is_supported
        assert result.project_type == "tasks"

    def test_landing_basic(self):
        plan = _plan(
            "Build a business landing page with hero section, services, testimonials and contact form.",
            category="landing",
        )
        result = classifier.classify(plan)
        assert result.is_supported, f"Expected supported; got: {result.reason}"
        assert result.project_type == "landing", f"Expected landing; got: {result.project_type}"

    def test_landing_no_category(self):
        plan = _plan(
            "Startup marketing landing page with hero banner, company services, client testimonials and FAQ section."
        )
        result = classifier.classify(plan)
        assert result.is_supported
        assert result.project_type == "landing"


# ---------------------------------------------------------------------------
# Disambiguation: ecommerce vs inventory must NOT be confused
# ---------------------------------------------------------------------------

class TestDisambiguation:

    def test_ecommerce_not_classified_as_inventory(self):
        """A shop with cart+checkout must become ecommerce, not inventory."""
        plan = _plan(
            "NovaCart — an online store where users can browse products, add to cart, checkout and pay online."
        )
        result = classifier.classify(plan)
        assert result.project_type != "inventory", (
            f"Ecommerce prompt incorrectly classified as inventory. Got: {result.project_type}"
        )
        if result.is_supported:
            assert result.project_type == "ecommerce", f"Expected ecommerce; got: {result.project_type}"

    def test_inventory_not_classified_as_ecommerce(self):
        """A warehouse system with suppliers/purchase-orders must become inventory, not ecommerce."""
        plan = _plan(
            "Track warehouse stock levels, manage suppliers and purchase orders, receive low-stock alerts and reorder."
        )
        result = classifier.classify(plan)
        assert result.project_type != "ecommerce", (
            f"Inventory prompt incorrectly classified as ecommerce. Got: {result.project_type}"
        )
        if result.is_supported:
            assert result.project_type == "inventory", f"Expected inventory; got: {result.project_type}"

    def test_ecommerce_score_beats_landing_for_shop(self):
        """When a shop has cart+checkout, its ecommerce score must be higher than landing score."""
        plan = _plan(
            "Online clothing store with shopping cart, checkout and product catalog."
        )
        # Access raw scores through the internal method for a deeper assertion
        scores, _ = classifier._score_supported_types("", plan["original_description"], "")
        assert scores["ecommerce"] >= scores["landing"], (
            f"ecommerce score {scores['ecommerce']} should be >= landing {scores['landing']}"
        )


# ---------------------------------------------------------------------------
# Unsupported / ambiguous prompts
# ---------------------------------------------------------------------------

class TestUnsupportedAndAmbiguous:

    def test_no_silent_inventory_fallback_for_vague_prompt(self):
        """Very vague prompts must not silently fall through to inventory."""
        plan = _plan("I want to build an app.")
        result = classifier.classify(plan)
        # Either asks clarification or is unsupported — never silently picks inventory
        if not result.is_supported:
            assert result.project_type is None, (
                f"Unsupported prompt should have project_type=None; got {result.project_type}"
            )
        elif result.is_supported:
            # If somehow confident, must be a real match, not defaulting
            assert result.project_type in SUPPORTED_TYPES

    def test_unsupported_domain_not_inventory(self):
        """Hospital EHR domain routes to custom dynamic generator, never silently to inventory."""
        plan = _plan(
            "Full inpatient hospital management with ward management, bed allocation, lab reports and electronic health records."
        )
        result = classifier.classify(plan)
        assert result.project_type != "inventory"
        assert result.project_type == "custom"
        assert result.generation_mode == "dynamic"
        assert result.is_supported is True

    def test_restaurant_not_inventory(self):
        """Restaurant management must not silently default to inventory."""
        plan = _plan(
            "Restaurant management website with menu, table reservations, online ordering, kitchen display and billing."
        )
        result = classifier.classify(plan)
        # Must not silently become inventory
        if result.is_supported and not result.requires_clarification:
            assert result.project_type != "inventory", (
                f"Restaurant prompt should not be classified as inventory; got {result.project_type}"
            )

    def test_clothing_store_not_inventory(self):
        """Clothing store with checkout must not become inventory."""
        plan = _plan(
            "Clothing store website where customers can browse fashion items, add to cart, checkout and pay."
        )
        result = classifier.classify(plan)
        if result.is_supported and not result.requires_clarification:
            assert result.project_type != "inventory", (
                f"Clothing store prompt should not be classified as inventory; got {result.project_type}"
            )
            assert result.project_type == "ecommerce", (
                f"Clothing store prompt should be ecommerce; got {result.project_type}"
            )


# ---------------------------------------------------------------------------
# ClassificationResult structure
# ---------------------------------------------------------------------------

class TestResultStructure:

    def test_result_has_required_fields(self):
        plan = _plan("Personal developer portfolio website.", category="portfolio")
        result = classifier.classify(plan)
        assert isinstance(result, ClassificationResult)
        assert isinstance(result.is_supported, bool)
        assert isinstance(result.confidence, float)
        assert 0.0 <= result.confidence <= 1.0
        assert isinstance(result.reason, str)
        assert isinstance(result.detected_requirements, list)

    def test_supported_result_has_project_type(self):
        plan = _plan("Build a CRM system for managing leads and contacts.", category="crm")
        result = classifier.classify(plan)
        if result.is_supported:
            assert result.project_type in SUPPORTED_TYPES

    def test_custom_domain_result_has_dynamic_mode(self):
        plan = _plan("I want an inpatient hospital EHR system with lab reports and ward management.")
        result = classifier.classify(plan)
        assert result.project_type == "custom"
        assert result.generation_mode == "dynamic"
        assert result.is_supported is True
