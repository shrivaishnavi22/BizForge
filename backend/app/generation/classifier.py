"""
Intelligent Project Classification & Custom Prompt Handler for BizForge AI (Phase 3).

Classifies natural-language software requirements into one of the six supported
templates (`portfolio`, `crm`, `inventory`, `tasks`, `ecommerce`, `landing`) using
multi-signal scoring, requirement extraction, optional LLM tie-breaking, ambiguity
detection, and explicit unsupported-domain detection.

Crucially, this module NEVER silently converts an unsupported or ambiguous custom
prompt into an unrelated template such as Inventory Management.
"""
from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


SUPPORTED_TYPES = ("portfolio", "crm", "inventory", "tasks", "ecommerce", "landing")

_TYPE_LABELS: Dict[str, str] = {
    "portfolio": "Personal Portfolio Website",
    "crm": "Customer Relationship Management (CRM)",
    "inventory": "Inventory Management System",
    "tasks": "Task Management & Kanban Board",
    "ecommerce": "E-Commerce Storefront",
    "landing": "Business / Startup Landing Page",
}

_GENERIC_CATEGORIES = {
    "",
    "general",
    "general software",
    "general business software",
    "custom",
    "custom software",
    "custom business software",
    "unspecified",
    "other",
    "web app",
    "application",
}

# Explicit unsupported domains that must NOT silently fall back to Inventory
_UNSUPPORTED_DOMAINS: Dict[str, Tuple[str, List[str]]] = {
    "hospital_ehr": (
        "Hospital Management / Inpatient EHR System",
        [
            "hospital management",
            "inpatient",
            "icu",
            "ward management",
            "electronic health record",
            "ehr system",
            "emr system",
            "pharmacy management",
            "lab reports",
            "bed allocation",
            "radiology",
        ],
    ),
    "learning_management": (
        "Learning Management System (LMS)",
        [
            "learning management",
            "lms",
            "online learning",
            "course enrollment",
            "student grades",
            "gradebook",
            "curriculum",
            "video lectures",
            "quiz grading",
            "e-learning platform",
            "elearning platform",
        ],
    ),
    "food_delivery": (
        "Food Delivery / Restaurant Ordering Application",
        [
            "food delivery",
            "restaurant ordering",
            "meal delivery",
            "delivery driver",
            "courier tracking",
            "kitchen display",
            "table reservation",
            "food ordering",
        ],
    ),
    "banking": (
        "Banking / Core Financial System",
        [
            "banking management",
            "banking system",
            "core banking",
            "wire transfer",
            "loan management",
            "checking account",
            "savings account",
            "bank account",
            "credit scoring",
        ],
    ),
    "real_estate": (
        "Real Estate / Property Management Platform",
        [
            "real estate",
            "property management",
            "property listing",
            "tenant lease",
            "rental property",
            "mortgage",
            "mls listing",
        ],
    ),
}

# Multi-signal keyword/phrase rules for the 6 supported templates
_CATEGORY_SIGNALS: Dict[str, List[str]] = {
    "inventory": ["inventory", "stock", "warehouse", "supply chain"],
    "crm": ["crm", "customer relationship"],
    "portfolio": ["portfolio", "personal website", "developer site"],
    "tasks": ["task", "kanban", "todo", "to-do", "project management", "appointment", "booking"],
    "ecommerce": ["ecommerce", "e-commerce", "online store", "online shop", "shopping"],
    "landing": ["landing", "business website", "company website"],
}

_STRONG_PHRASES: Dict[str, List[str]] = {
    "portfolio": [
        "developer portfolio",
        "personal portfolio",
        "portfolio website",
        "personal website",
        "projects showcase",
        "skills section",
        "about me",
        "resume",
        "profile, skills",
        "skills, projects",
        "skills and projects",
    ],
    "crm": [
        "customer relationship",
        "crm",
        "lead tracking",
        "sales pipeline",
        "deal pipeline",
        "sales opportunities",
        "follow-up",
        "follow up",
        "contact management",
        "managing customers",
        "sales rep",
        "account management",
    ],
    "inventory": [
        "inventory management",
        "inventory system",
        "stock levels",
        "stock level",
        "stock quantities",
        "low-stock",
        "low stock",
        "warehouse management",
        "purchase orders",
        "stock alerts",
        "restock",
    ],
    "tasks": [
        "task management",
        "kanban",
        "kanban board",
        "to-do",
        "todo",
        "sprint",
        "backlog",
        "task assignments",
        "priorities, deadlines",
        "priorities and deadlines",
        "project management",
        "appointment booking",
        "doctor schedules",
        "patient registration",
    ],
    "ecommerce": [
        "e-commerce",
        "ecommerce",
        "shopping cart",
        "checkout",
        "storefront",
        "online store",
        "online shop",
        "online shopping",
        "product catalogue",
        "product catalog",
        "cart, orders",
        "cart and orders",
        "buy online",
        "add to cart",
    ],
    "landing": [
        "landing page",
        "startup landing",
        "hero section",
        "testimonials",
        "business website",
        "company website",
        "marketing page",
        "agency website",
        "brand, team and services",
        "single page marketing",
    ],
}

_SUPPORTING_WORDS: Dict[str, List[str]] = {
    "portfolio": ["portfolio", "skills", "experience", "resume", "projects", "showcase", "bio"],
    "crm": ["crm", "leads", "deals", "customers", "pipeline", "contacts", "prospects"],
    "inventory": ["inventory", "warehouse", "stock", "sku", "suppliers", "purchases"],
    "tasks": ["tasks", "kanban", "board", "deadlines", "assignees", "priorities", "appointments"],
    # "product" and "products" deliberately excluded from ecommerce supporting words to avoid
    # bleeding into inventory prompts; ecommerce is already covered by strong phrases.
    "ecommerce": ["cart", "checkout", "orders", "catalog", "catalogue", "shop", "storefront"],
    "landing": ["landing", "hero", "testimonials", "faq", "cta", "startup"],
}


class ClassificationResult(BaseModel):
    """Structured output of ProjectClassifier."""

    project_type: Optional[str] = Field(
        default=None,
        description="Matched template key ('portfolio'|'crm'|'inventory'|'tasks'|'ecommerce'|'landing'|'custom') or None if clarification is needed.",
    )
    generation_mode: str = Field(
        default="template",
        description="'template' for one of the 6 built-in templates, 'dynamic' for universal custom generation, 'clarification' if too vague.",
    )
    business_domain: str = Field(default="", description="Identified business domain for dynamic generation.")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    is_supported: bool = False
    requires_clarification: bool = False
    clarification_question: Optional[str] = None
    reason: str = ""
    detected_requirements: List[str] = Field(default_factory=list)
    unsupported_reason: Optional[str] = None
    candidate_types: List[str] = Field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


def extract_requirements(project_plan: Dict[str, Any]) -> List[str]:
    """Preserve explicit user requirements from analysis and raw description."""
    reqs: List[str] = []
    seen: set[str] = set()

    def _add(item: str) -> None:
        cleaned = re.sub(r"\s+", " ", (item or "").strip())
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            reqs.append(cleaned)

    analysis = project_plan.get("analysis") or {}
    functional = analysis.get("functional") or {}
    for feat in functional.get("requested_features") or []:
        _add(str(feat))
    for mod in functional.get("modules") or []:
        if isinstance(mod, dict) and mod.get("name"):
            _add(str(mod["name"]))
        elif isinstance(mod, str):
            _add(mod)

    description = project_plan.get("original_description") or ""
    for part in re.split(r"[.\n;]+", description):
        if len(part.strip()) >= 8:
            _add(part)

    return reqs[:20]


class ProjectClassifier:
    """
    Multi-signal project classifier with confidence scoring, ambiguity detection,
    optional LLM fallback hook, and honest unsupported-domain reporting.
    """

    @staticmethod
    def _score_supported_types(
        category: str,
        description: str,
        module_names: str,
    ) -> Tuple[Dict[str, float], Dict[str, List[str]]]:
        cat_lower = category.lower().strip()
        combined = f" {cat_lower} {module_names.lower()} {description.lower()} "

        scores: Dict[str, float] = {t: 0.0 for t in SUPPORTED_TYPES}
        matched_signals: Dict[str, List[str]] = {t: [] for t in SUPPORTED_TYPES}

        # 1. Explicit category signal (ignore generic placeholders)
        if cat_lower not in _GENERIC_CATEGORIES:
            for ptype, cat_kws in _CATEGORY_SIGNALS.items():
                if any(kw in cat_lower for kw in cat_kws):
                    scores[ptype] += 0.55
                    matched_signals[ptype].append(f"category:{category}")

        # 2. Strong multi-word phrase signals
        for ptype, phrases in _STRONG_PHRASES.items():
            hits = 0
            for phrase in phrases:
                if re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", combined):
                    hits += 1
                    matched_signals[ptype].append(phrase)
            if hits:
                scores[ptype] += min(0.65, 0.35 + (hits - 1) * 0.15)

        # 3. Supporting single-word signals (capped so single words alone don't overfit)
        for ptype, words in _SUPPORTING_WORDS.items():
            word_hits = 0
            for w in words:
                if re.search(rf"\b{re.escape(w)}\b", combined):
                    word_hits += 1
                    if w not in matched_signals[ptype]:
                        matched_signals[ptype].append(w)
            if word_hits:
                scores[ptype] += min(0.30, word_hits * 0.10)

        # Disambiguation guards:
        # "Retail business website showcasing our store brand, team and services" -> landing, not ecommerce/inventory
        if "website" in combined and "showcasing" in combined and "cart" not in combined and "checkout" not in combined:
            scores["landing"] += 0.20

        # Ecommerce: cart/checkout/online-shopping strongly indicate ecommerce over landing/inventory
        if any(kw in combined for kw in ["cart", "checkout", "online shopping", "buy online", "add to cart"]):
            scores["ecommerce"] += 0.20
            scores["landing"] = max(0.0, round(scores["landing"] - 0.20, 2))
            scores["inventory"] = max(0.0, round(scores["inventory"] - 0.10, 2))

        # Inventory: supplier/warehouse/stock terms disambiguate away from ecommerce
        if any(kw in combined for kw in ["supplier", "warehouse", "low stock", "low-stock", "restock",
                                         "purchase orders", "purchase order", "stock alert"]):
            scores["inventory"] += 0.15
            scores["ecommerce"] = max(0.0, round(scores["ecommerce"] - 0.10, 2))

        # Clamp to [0.0, 1.0]
        for ptype in scores:
            scores[ptype] = round(min(1.0, scores[ptype]), 2)

        return scores, matched_signals

    @staticmethod
    def _detect_unsupported_domain(category: str, description: str, module_names: str) -> Optional[Tuple[str, str]]:
        combined = f"{category} {module_names} {description}".lower()
        for domain_key, (label, keywords) in _UNSUPPORTED_DOMAINS.items():
            for kw in keywords:
                if re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", combined):
                    return domain_key, label
        return None

    def classify(
        self,
        project_plan: Dict[str, Any],
        llm_classifier: Optional[Callable[[Dict[str, Any]], Optional[Dict[str, Any]]]] = None,
    ) -> ClassificationResult:
        """
        Classify a project plan into a structured ClassificationResult.

        Never silently falls back to `inventory` when the prompt is unsupported or ambiguous.
        """
        category = (project_plan.get("category") or "").strip()
        description = (project_plan.get("original_description") or "").strip()
        analysis = project_plan.get("analysis") or {}
        functional = analysis.get("functional") or {}
        module_names = " ".join(
            m.get("name", "") if isinstance(m, dict) else str(m)
            for m in (functional.get("modules") or [])
        )

        detected_reqs = extract_requirements(project_plan)
        scores, signals = self._score_supported_types(category, description, module_names)
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        top_type, top_score = ranked[0]
        second_type, second_score = ranked[1]

        # 1. Check explicit unsupported domains first when no supported template has an explicit high-confidence match
        unsupported = self._detect_unsupported_domain(category, description, module_names)
        if unsupported and top_score < 0.55:
            _, domain_label = unsupported
            # Clinic appointment scheduling with explicit appointment booking / doctor schedules
            # maps compatibly to the `tasks` workflow template (preserving existing Phase 7 support).
            if unsupported[0] == "hospital_ehr" and "hospital" not in f"{category} {description}".lower() and any(
                k in f"{category} {description}".lower()
                for k in ("appointment booking", "doctor schedules", "clinic appointment")
            ):
                return ClassificationResult(
                    project_type="tasks",
                    confidence=0.72,
                    is_supported=True,
                    requires_clarification=False,
                    reason=(
                        "Healthcare/clinic appointment scheduling detected — using the Task/Workflow "
                        "template as the closest compatible base while preserving patient/appointment requirements."
                    ),
                    detected_requirements=detected_reqs,
                    candidate_types=["tasks"],
                )

            return ClassificationResult(
                project_type="custom",
                generation_mode="dynamic",
                business_domain=domain_label,
                confidence=0.85,
                is_supported=True,
                requires_clarification=False,
                clarification_question=None,
                reason=(
                    f"'{domain_label}' detected — routing to BizForge Universal Dynamic Website Generator "
                    "instead of forcing an unrelated fixed template."
                ),
                detected_requirements=detected_reqs,
                candidate_types=["custom"],
            )

        # 1b. Distinct non-template business domains (hotel, gym, salon, restaurant, school, etc.)
        # must not be hijacked by feature words like "appointment booking" or "pricing" into tasks/landing.
        _CUSTOM_BUSINESS_SIGNALS = [
            ("Restaurant & Food Service", ["restaurant", "bistro", "cafe", "bakery", "catering"]),
            ("Hotel & Hospitality", ["hotel", "resort", "hostel", "lodging", "room booking"]),
            ("Gym & Fitness", ["gym", "fitness", "crossfit", "pilates", "yoga studio"]),
            ("Salon & Beauty", ["salon", "beauty studio", "skincare", "barber", "haircut"]),
            ("School & Education", ["school", "college", "university", "academy", "admissions"]),
            ("Travel & Tourism", ["travel agency", "tour packages", "itinerary", "vacation"]),
            ("Event Management", ["event management", "wedding planner", "conference", "venue booking"]),
            ("SaaS Product", ["saas", "subscription plans", "software platform"]),
            ("Job Portal", ["job portal", "job board", "careers portal", "recruiting"]),
            ("Legal & Consultancy", ["law firm", "legal consultancy", "attorney", "interior design"]),
        ]
        cat_lower = category.lower().strip()
        if cat_lower in _GENERIC_CATEGORIES or not any(
            kw in cat_lower for kws in _CATEGORY_SIGNALS.values() for kw in kws
        ):
            combined_text = f"{category} {module_names} {description}".lower()
            for dom_label, dom_kws in _CUSTOM_BUSINESS_SIGNALS:
                if any(re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", combined_text) for kw in dom_kws):
                    return ClassificationResult(
                        project_type="custom",
                        generation_mode="dynamic",
                        business_domain=dom_label,
                        confidence=0.85,
                        is_supported=True,
                        requires_clarification=False,
                        reason=(
                            f"'{dom_label}' detected — routing to BizForge Universal Dynamic Website Generator "
                            "while preserving all requested features (e.g. booking, cart, pricing)."
                        ),
                        detected_requirements=detected_reqs,
                        candidate_types=["custom"],
                    )

        # 2. Ambiguity check: two strong competing candidates with close scores
        if top_score >= 0.35 and second_score >= 0.35 and (top_score - second_score) < 0.15:
            # Optional LLM tie-breaker
            if llm_classifier is not None:
                try:
                    llm_res = llm_classifier(project_plan)
                    if isinstance(llm_res, dict) and llm_res.get("project_type") in SUPPORTED_TYPES:
                        chosen = llm_res["project_type"]
                        return ClassificationResult(
                            project_type=chosen,
                            confidence=float(llm_res.get("confidence", 0.75)),
                            is_supported=True,
                            requires_clarification=False,
                            reason=llm_res.get("reason") or f"Resolved ambiguity via LLM classification to '{chosen}'.",
                            detected_requirements=detected_reqs,
                            candidate_types=[top_type, second_type],
                        )
                except Exception:
                    pass  # Fall through gracefully to user clarification

            label_a = _TYPE_LABELS.get(top_type, top_type)
            label_b = _TYPE_LABELS.get(second_type, second_type)
            return ClassificationResult(
                project_type=None,
                confidence=round(top_score, 2),
                is_supported=False,
                requires_clarification=True,
                clarification_question=(
                    f"Your requirements match both {label_a} and {label_b}. "
                    f"Which primary application type would you like BizForge to build?"
                ),
                reason=f"Ambiguous prompt between '{top_type}' ({top_score}) and '{second_type}' ({second_score}).",
                detected_requirements=detected_reqs,
                candidate_types=[top_type, second_type],
            )

        # 3. Clear supported match
        if top_score >= 0.30:
            sig_text = ", ".join(signals[top_type][:4]) or "domain match"
            return ClassificationResult(
                project_type=top_type,
                confidence=top_score,
                is_supported=True,
                requires_clarification=False,
                reason=f"Matched '{top_type}' template (confidence {top_score:.2f}; signals: {sig_text}).",
                detected_requirements=detected_reqs,
                candidate_types=[top_type],
            )

        # 4. Optional LLM classification when deterministic score is too low
        if llm_classifier is not None:
            try:
                llm_res = llm_classifier(project_plan)
                if isinstance(llm_res, dict):
                    if llm_res.get("is_supported") and llm_res.get("project_type") in SUPPORTED_TYPES:
                        chosen = llm_res["project_type"]
                        return ClassificationResult(
                            project_type=chosen,
                            confidence=float(llm_res.get("confidence", 0.7)),
                            is_supported=True,
                            requires_clarification=False,
                            reason=llm_res.get("reason") or f"Classified as '{chosen}' via LLM analysis.",
                            detected_requirements=detected_reqs,
                            candidate_types=[chosen],
                        )
                    if llm_res.get("is_supported") is False:
                        return ClassificationResult(
                            project_type=None,
                            confidence=float(llm_res.get("confidence", 0.7)),
                            is_supported=False,
                            requires_clarification=bool(llm_res.get("requires_clarification", False)),
                            clarification_question=llm_res.get("clarification_question"),
                            reason=llm_res.get("reason") or "Prompt is not supported by existing templates.",
                            unsupported_reason=llm_res.get("unsupported_reason") or llm_res.get("reason"),
                            detected_requirements=detected_reqs,
                        )
            except Exception:
                pass  # LLM unavailable or failed; handle safely below

        # 5. Any legitimate custom business prompt with enough domain/feature substance
        # routes to the Universal Dynamic Generator instead of failing or falling back to Inventory.
        _STOPWORDS = {
            "i", "want", "to", "build", "create", "make", "a", "an", "the", "app", "application",
            "website", "web", "site", "system", "platform", "software", "for", "with", "and", "of",
        }
        meaningful_tokens = [
            t for t in re.findall(r"[a-z0-9]+", f"{category} {description}".lower())
            if t not in _STOPWORDS and len(t) > 2
        ]
        if len(meaningful_tokens) >= 3 or (category.lower() not in _GENERIC_CATEGORIES and len(category) >= 3):
            inferred_domain = (
                (analysis.get("project_info") or {}).get("domain")
                or (category if category.lower() not in _GENERIC_CATEGORIES else "")
                or " ".join(meaningful_tokens[:3]).title()
            )
            return ClassificationResult(
                project_type="custom",
                generation_mode="dynamic",
                business_domain=inferred_domain,
                confidence=0.75,
                is_supported=True,
                requires_clarification=False,
                reason=(
                    f"Custom business domain ('{inferred_domain}') detected — routing to BizForge "
                    "Universal Dynamic Website Generator."
                ),
                detected_requirements=detected_reqs,
                candidate_types=["custom"],
            )

        # 6. Truly vague prompt -> require clarification instead of silent Inventory fallback
        return ClassificationResult(
            project_type=None,
            generation_mode="clarification",
            confidence=top_score,
            is_supported=False,
            requires_clarification=True,
            clarification_question=(
                "Could you describe your business type and the key pages or features "
                "you want on your website?"
            ),
            reason=(
                "Prompt is too vague to identify a business domain or features. "
                "Refusing silent fallback to Inventory."
            ),
            detected_requirements=detected_reqs,
        )


project_classifier = ProjectClassifier()
