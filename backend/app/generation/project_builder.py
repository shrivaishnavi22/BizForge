"""
Project Builder for BizForge AI Code Generation Engine.
Executes 7 sequential stages to generate a complete, working software project.

PHASE 5: Project-type-aware generation — routes to the correct template based on
the approved project's category and AI-analyzed modules, so that a CRM prompt
generates a CRM, a portfolio prompt generates a portfolio, etc.
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict

from app.generation.auto_fixer import auto_fixer
from app.generation.error_detector import error_detector
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.template_engine import template_engine
from app.generation.validation import code_validator
from app.generation.test_runner import test_runner
from app.generation.classifier import project_classifier


STAGES = [
    {"id": "understanding_requirements", "name": "Understanding requirements", "progress": 10},
    {"id": "generating_backend", "name": "Generating backend", "progress": 30},
    {"id": "generating_frontend", "name": "Generating frontend", "progress": 50},
    {"id": "creating_database", "name": "Creating database integration", "progress": 65},
    {"id": "implementing_business_logic", "name": "Implementing business logic", "progress": 80},
    {"id": "running_validation", "name": "Validating generated code", "progress": 93},
    {"id": "preparing_application", "name": "Preparing application", "progress": 100},
]


class DetectedType(str):
    """String subclass that allows unpacking (type, reason) and backward-compatible string comparison."""

    def __new__(cls, ptype: str, reason: str = "") -> "DetectedType":
        obj = super().__new__(cls, ptype)
        obj._reason = reason
        return obj

    @property
    def type(self) -> str:
        return str(self)

    @property
    def reason(self) -> str:
        return self._reason

    def __iter__(self):
        return iter((str(self), self._reason))


def _detect_project_type(project_plan: Dict[str, Any]) -> DetectedType:
    """
    Determine the template type to use based on the approved project plan.
    
    Priority order:
      1. Category string from the project plan (most reliable)
      2. Module names from the AI analysis
      3. Keywords in the original description
      4. Fallback: inventory (the most fully-featured available template)
    
    Returns DetectedType (which acts as a string and unpacks into (type, reason)).
    One of: 'inventory' | 'crm' | 'portfolio' | 'tasks' | 'ecommerce' | 'landing'
    """
    category = (project_plan.get("category") or "").lower()
    description = (project_plan.get("original_description") or "").lower()

    # --- Priority 1: Explicit Category string matching ---
    if any(k in category for k in ["inventory", "stock", "warehouse", "supply chain"]):
        return DetectedType("inventory", "Category field explicitly matches inventory/stock/warehouse")
    if any(k in category for k in ["crm", "customer relationship"]):
        return DetectedType("crm", "Category field explicitly matches CRM")
    if any(k in category for k in ["portfolio", "personal website", "developer site"]):
        return DetectedType("portfolio", "Category field explicitly matches portfolio/personal website")
    if any(k in category for k in ["task", "kanban", "todo", "project management"]):
        return DetectedType("tasks", "Category field explicitly matches task management/kanban")
    if any(k in category for k in ["ecommerce", "e-commerce", "online store", "shop"]):
        return DetectedType("ecommerce", "Category field explicitly matches e-commerce/online store")
    if any(k in category for k in ["landing", "business website", "company website"]):
        return DetectedType("landing", "Category field explicitly matches landing/business website")
    if any(k in category for k in ["clinic", "hospital", "healthcare", "medical", "appointment", "booking"]):
        return DetectedType("tasks", "Category is healthcare/clinic — using appointment-booking (task) template as closest compatible match")

    # Pull module names from the saved analysis if available
    analysis = project_plan.get("analysis") or {}
    functional = analysis.get("functional") or {}
    module_names = " ".join(
        m.get("name", "") for m in functional.get("modules", [])
    ).lower()

    combined = f"{category} {module_names} {description}"

    # --- Priority 2: Inventory & Stock explicit keywords ---
    if any(kw in combined for kw in [
        "inventory", "stock levels", "stock level", "low-stock", "low stock", "warehouse",
        "supplier", "purchase stock", "purchases, sales", "stock update", "stock alerts",
        "products, suppliers"
    ]):
        return DetectedType("inventory", "Inventory/stock keywords found in description or modules")

    # --- Landing Page (checked before generic site keywords) ---
    if any(kw in combined for kw in [
        "landing page", "landing", "startup landing", "hero section", "company website",
        "business website", "marketing page", "agency website"
    ]):
        return DetectedType("landing", "Landing/business website keywords found in description or modules")

    # --- Portfolio / developer site ---
    if any(kw in combined for kw in [
        "portfolio", "personal website", "developer site", "projects showcase",
        "skills section", "about me", "resume", "developer portfolio",
        "profile, skills", "skills, projects", "skills and projects"
    ]):
        return DetectedType("portfolio", "Portfolio keywords found in description or modules")

    # --- CRM ---
    if any(kw in combined for kw in [
        "crm", "customer relationship", "lead", "pipeline", "deal", "contact management",
        "sales rep", "sales manager", "follow-up", "account management", "sales opportunities",
        "managing customers"
    ]):
        return DetectedType("crm", "CRM keywords found in description or modules")

    # --- Task Management & Kanban ---
    if any(kw in combined for kw in [
        "task management", "kanban", "todo", "to-do", "sprint", "backlog", "agile", "board",
        "taskflow", "task assignments", "priorities, deadlines", "priorities and deadlines"
    ]):
        return DetectedType("tasks", "Task management/kanban keywords found in description or modules")

    # --- E-Commerce & Online Store ---
    if any(kw in combined for kw in [
        "ecommerce", "e-commerce", "shopping cart", "checkout", "storefront", "online store",
        "online shop", "shopping store", "product catalogue", "product catalog", "cart, orders",
        "cart and orders"
    ]):
        return DetectedType("ecommerce", "E-commerce/shopping keywords found in description or modules")

    # --- Healthcare / Clinic custom detection ---
    if any(kw in combined for kw in [
        "clinic", "hospital", "patient", "doctor", "appointment", "medical", "healthcare",
        "physician", "nurse", "prescription", "diagnosis", "appointment booking", "doctor schedules"
    ]):
        return DetectedType("tasks", "Healthcare/clinic keywords detected — using appointment-booking (task) template as closest available match")

    # --- Fallback: inventory ---
    return DetectedType("inventory", "No specific category matched — defaulting to inventory (most feature-complete template)")


class ProjectBuilder:
    """Builds and writes a complete software application project."""

    def build_project(
        self,
        project_plan: Dict[str, Any],
        on_stage_change: Callable[[str, int, str], None],
        on_log: Callable[[str], None],
    ) -> Dict[str, Any]:
        """
        Executes the 7 stages of code generation.
        Routes to the correct template based on the approved project type.
        """
        project_name = project_plan.get("project_name", "Generated Application")
        base_slug = sanitize_project_name(project_name)
        classification = project_classifier.classify(project_plan)
        if not classification.is_supported:
            raise ValueError(f"Unsupported prompt: {classification.reason}")
        project_type = classification.project_type
        detection_reason = classification.reason

        # --- Slug collision prevention ---
        slug = base_slug
        collision_index = 2
        while file_manager.project_exists(slug):
            slug = f"{base_slug}-{collision_index}"
            collision_index += 1

        on_log(f"Starting code generation for '{project_name}' (type: {project_type}, slug: '{slug}')")
        if slug != base_slug:
            on_log(f"[Slug] Directory '{base_slug}' already exists — using '{slug}' to avoid overwrite.")
        on_log(f"[Type Detection] {detection_reason}")

        # --- Stage 1: Understanding requirements ---
        on_stage_change(
            "understanding_requirements", 10,
            f"Understanding approved requirements for {project_type} project..."
        )
        on_log(f"[Stage 1/7] Detected project type: '{project_type}' — selecting matching template...")
        project_dir = file_manager.ensure_project_dir(slug)
        on_log(f"Project workspace ready at generated_projects/{slug}/")
        time.sleep(0.3)

        # Retrieve the appropriate template files
        on_log(f"[Template Engine] Loading '{project_type}' template for '{project_name}'...")
        all_files = template_engine.get_project_files(
            project_type=project_type,
            project_name=project_name,
            project_plan=project_plan,
        )
        on_log(f"Template loaded: {len(all_files)} source files ready for generation.")
        time.sleep(0.2)

        # --- Stage 2: Generating backend ---
        on_stage_change(
            "generating_backend", 30,
            "Generating FastAPI backend — routes, models, security, configuration..."
        )
        on_log("[Stage 2/7] Writing Python FastAPI backend files...")
        backend_files = {
            k: v for k, v in all_files.items()
            if k.startswith("backend/") and "routes" not in k
        }
        for path, content in backend_files.items():
            file_manager.write_file(slug, path, content)
            on_log(f"  + {path}")
        time.sleep(0.3)

        # --- Stage 3: Generating frontend ---
        on_stage_change(
            "generating_frontend", 50,
            "Generating React 19 + Tailwind CSS UI — components, pages, navigation..."
        )
        on_log("[Stage 3/7] Writing React frontend application...")
        frontend_base = {
            k: v for k, v in all_files.items()
            if k.startswith("frontend/") and "pages" not in k
        }
        for path, content in frontend_base.items():
            file_manager.write_file(slug, path, content)
            on_log(f"  + {path}")
        time.sleep(0.3)

        # --- Stage 4: Creating database integration ---
        on_stage_change(
            "creating_database", 65,
            "Creating database schema and persistent document store..."
        )
        on_log("[Stage 4/7] Writing database models and connectivity layer...")
        db_file = all_files.get("backend/app/core/database.py", "")
        if db_file:
            file_manager.write_file(slug, "backend/app/core/database.py", db_file)
            on_log("  + backend/app/core/database.py")
        time.sleep(0.2)

        # --- Stage 5: Implementing business logic ---
        on_stage_change(
            "implementing_business_logic", 80,
            f"Implementing {project_type}-specific business logic, API routes, and UI pages..."
        )
        on_log("[Stage 5/7] Writing API route handlers and page components...")
        routes_and_pages = {
            k: v for k, v in all_files.items()
            if "routes" in k or "pages" in k
        }
        for path, content in routes_and_pages.items():
            file_manager.write_file(slug, path, content)
            on_log(f"  + {path}")
        time.sleep(0.3)

        # --- Stage 6: Validation & Quality Gate ---
        on_stage_change(
            "running_validation", 93,
            "Running universal code validation and quality gate checks..."
        )
        on_log("[Stage 6/7] Validating syntax, imports, and structure of all generated files...")
        val_result = code_validator.validate_generated_files(all_files)

        if not val_result.is_valid:
            error_str = "; ".join(val_result.errors[:5])
            on_log(f"Static code validation failed: {error_str}")
            raise ValueError(f"Code validation failed: {error_str}")

        disk_val = error_detector.run_full_validation(project_dir, include_deps=False)
        repair_report: Dict[str, Any] = {"attempts_performed": 0, "repairs": []}
        if not disk_val.get("is_valid", False):
            on_log("[Quality Gate] Issues detected on disk; running bounded repair attempts...")
            repair_report = auto_fixer.attempt_bounded_repairs(project_dir, allow_ai=False, include_deps=False)
            disk_val = repair_report.get("validation", disk_val)
            if not disk_val.get("is_valid", False):
                crit = [
                    e.get("message", "")
                    for e in disk_val.get("errors", [])
                    if e.get("severity") in ("critical", "error")
                ]
                err_summary = "; ".join(crit[:5]) or "Critical validation errors remain."
                on_log(f"[Quality Gate] FAILED after {repair_report.get('attempts_performed', 0)} repair attempt(s): {err_summary}")
                raise ValueError(f"Quality gate validation failed: {err_summary}")

        on_log(
            f"Code validation passed: {val_result.stats['total_files']} files, "
            f"{val_result.stats['total_lines_of_code']} LOC."
        )

        on_log("Executing backend sanity integration test suite...")
        test_res = test_runner.run_backend_tests(project_dir)
        if not test_res.get("success"):
            fail_details = "; ".join(test_res.get("failures", [])[:3]) or test_res.get("message", "Unknown test failure")
            on_log(f"[Quality Gate] Backend integration tests FAILED: {fail_details}")
            raise ValueError(f"Backend integration tests failed: {fail_details}")
        on_log(f"Backend test verification passed: {test_res.get('message')}")

        # --- Stage 7: Preparing application ---
        on_stage_change(
            "preparing_application", 100,
            "Finalizing documentation, build packaging, and launch configuration..."
        )
        on_log("[Stage 7/7] Writing README, environment configs, and launch scripts...")
        root_files = {
            k: v for k, v in all_files.items()
            if not k.startswith("backend/") and not k.startswith("frontend/")
        }
        for path, content in root_files.items():
            file_manager.write_file(slug, path, content)
            on_log(f"  + {path}")

        on_log(
            f"SUCCESS: Generated '{project_name}' ({project_type}) is complete and runnable!"
        )

        return {
            "project_name": project_name,
            "project_type": project_type,
            "detection_reason": detection_reason,
            "slug": slug,
            "directory": str(project_dir),
            "total_files": len(all_files),
            "stats": val_result.stats,
            "validation": {
                **val_result.to_dict(),
                "disk_validation": disk_val,
            },
            "repair_attempts": repair_report.get("attempts_performed", 0),
            "repairs": repair_report.get("repairs", []),
            "test_results": test_res,
        }


project_builder = ProjectBuilder()
