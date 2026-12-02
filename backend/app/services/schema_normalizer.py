"""
Schema Normalization Layer for BizForge AI.
Safely normalizes raw JSON output from local LLMs (such as Ollama qwen2.5-coder:1.5b)
before Pydantic schema validation.

Handles common LLM quirks:
- Single string provided where a List[str] is expected.
- Dictionary provided where a List[str] is expected (extracts keys & values as requirement statements).
- String provided for modules instead of FunctionalModule objects.
- Dictionary provided for modules without standard 'name'/'description'/'features'.
- Missing or null fields substituted with schema-safe defaults without discarding content.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional


def normalize_string_list(val: Any) -> List[str]:
    """
    Normalize any input into a clean List[str].
    - If already list: cleans items and flattens nested structures.
    - If dict: converts entries into 'Key: Value' requirement strings.
    - If string: splits bullet points or lines if present, else returns [val].
    - If None/empty: returns [].
    """
    if val is None:
        return []

    if isinstance(val, list):
        result: List[str] = []
        for item in val:
            if item is None:
                continue
            if isinstance(item, str):
                s = item.strip()
                if s:
                    result.append(s)
            elif isinstance(item, dict):
                # Dict inside a string list (e.g. [{"auth": "JWT"}, {"roles": "Admin"}])
                for k, v in item.items():
                    k_clean = str(k).replace("_", " ").strip().title()
                    if isinstance(v, list):
                        for sub_v in v:
                            if sub_v:
                                result.append(f"{k_clean}: {sub_v}")
                    elif v is not None and str(v).strip():
                        result.append(f"{k_clean}: {v}")
            elif isinstance(item, list):
                result.extend(normalize_string_list(item))
            else:
                s = str(item).strip()
                if s:
                    result.append(s)
        return result

    if isinstance(val, dict):
        result = []
        for k, v in val.items():
            k_clean = str(k).replace("_", " ").strip().title()
            if isinstance(v, list):
                for sub_v in v:
                    if sub_v is not None and str(sub_v).strip():
                        result.append(f"{k_clean}: {str(sub_v).strip()}")
            elif isinstance(v, dict):
                for sub_k, sub_v in v.items():
                    if sub_v is not None and str(sub_v).strip():
                        result.append(f"{k_clean} - {str(sub_k).title()}: {str(sub_v).strip()}")
            elif v is not None and str(v).strip():
                result.append(f"{k_clean}: {str(v).strip()}")
            elif k_clean:
                # Key alone without value
                result.append(k_clean)
        return result

    if isinstance(val, str):
        cleaned = val.strip()
        if not cleaned or cleaned.lower() in ("none", "n/a", "null", "none noted"):
            return []
        # Check if multiple lines or bullet points are present
        lines = [line.strip().lstrip("*-•1234567890.) ") for line in cleaned.splitlines() if line.strip()]
        if len(lines) > 1:
            return [l for l in lines if l]
        # Check for semicolon or bullet delimited strings
        if ";" in cleaned:
            parts = [p.strip() for p in cleaned.split(";") if p.strip()]
            if len(parts) > 1:
                return parts
        # Check for comma delimited strings
        if "," in cleaned:
            parts = [p.strip() for p in cleaned.split(",") if p.strip()]
            if len(parts) > 1:
                return parts
        return [cleaned]

    s = str(val).strip()
    return [s] if s else []


def normalize_functional_modules(val: Any) -> List[Dict[str, Any]]:
    """
    Normalize module input into a list of FunctionalModule dictionaries:
    Each dict conforming to:
    {
        "name": str,
        "description": str,
        "features": List[str]
    }
    """
    if not val:
        return []

    modules: List[Dict[str, Any]] = []

    # Case 1: Dict of modules, e.g., {"Auth": "User login", "Catalog": {"description": "...", "features": [...]}}
    if isinstance(val, dict):
        for mod_name, mod_data in val.items():
            name_clean = str(mod_name).strip()
            if isinstance(mod_data, dict):
                desc = (
                    mod_data.get("description")
                    or mod_data.get("desc")
                    or mod_data.get("summary")
                    or f"Module managing {name_clean} functionality."
                )
                features = normalize_string_list(
                    mod_data.get("features")
                    or mod_data.get("capabilities")
                    or mod_data.get("items")
                )
            elif isinstance(mod_data, list):
                desc = f"Module managing {name_clean} capabilities."
                features = normalize_string_list(mod_data)
            elif isinstance(mod_data, str) and mod_data.strip():
                desc = mod_data.strip()
                features = []
            else:
                desc = f"Module for {name_clean}."
                features = []

            modules.append({
                "name": name_clean,
                "description": str(desc),
                "features": features,
            })
        return modules

    # Case 2: List of modules
    if isinstance(val, list):
        for idx, item in enumerate(val):
            if item is None:
                continue

            # Case 2a: Item is already a dictionary
            if isinstance(item, dict):
                name = (
                    item.get("name")
                    or item.get("module_name")
                    or item.get("title")
                    or f"Module {idx + 1}"
                )
                desc = (
                    item.get("description")
                    or item.get("desc")
                    or item.get("summary")
                    or item.get("scope")
                    or f"Provides operational capabilities for {name}."
                )
                features = normalize_string_list(
                    item.get("features")
                    or item.get("capabilities")
                    or item.get("feature_list")
                    or item.get("items")
                )
                modules.append({
                    "name": str(name).strip(),
                    "description": str(desc).strip(),
                    "features": features,
                })

            # Case 2b: Item is a string (e.g. "Frontend", "Admin Dashboard: Manages users and settings")
            elif isinstance(item, str):
                s = item.strip()
                if not s:
                    continue
                if ":" in s:
                    parts = s.split(":", 1)
                    name = parts[0].strip()
                    desc = parts[1].strip() or f"Module for {name}."
                elif " - " in s:
                    parts = s.split(" - ", 1)
                    name = parts[0].strip()
                    desc = parts[1].strip() or f"Module for {name}."
                else:
                    name = s
                    desc = f"Core module responsible for {s}."

                modules.append({
                    "name": name,
                    "description": desc,
                    "features": [],
                })
            else:
                name_str = str(item).strip()
                modules.append({
                    "name": name_str or f"Module {idx + 1}",
                    "description": f"Module handling {name_str}.",
                    "features": [],
                })

        return modules

    # Case 3: Single string describing modules
    if isinstance(val, str):
        return normalize_functional_modules([val])

    return modules


def normalize_requirement_analysis(
    data: Any,
    fallback_description: str = "",
    fallback_category: str = "General Business Software",
    fallback_project_name: str = "",
) -> Dict[str, Any]:
    """
    Normalizes raw LLM output dict into a structure strictly conforming to
    RequirementAnalysis schema.
    """
    if not isinstance(data, dict):
        data = {}

    # --- Project Info ---
    raw_info = data.get("project_info")
    if not isinstance(raw_info, dict):
        raw_info = {}

    project_name = (
        raw_info.get("project_name")
        or raw_info.get("name")
        or fallback_project_name
        or "Custom Business Application"
    )
    category = (
        raw_info.get("category")
        or fallback_category
        or "General Business Software"
    )
    domain = raw_info.get("domain") or ""
    description = (
        raw_info.get("description")
        or raw_info.get("summary")
        or fallback_description
        or "Comprehensive business software system."
    )
    target_users = normalize_string_list(
        raw_info.get("target_users")
        or raw_info.get("users")
        or raw_info.get("audience")
    )
    if not target_users:
        target_users = ["General Users", "System Administrator"]

    main_problem = (
        raw_info.get("main_problem")
        or raw_info.get("problem_statement")
        or raw_info.get("problem")
        or "Automating core business operations and data persistence."
    )

    project_info = {
        "project_name": str(project_name).strip(),
        "category": str(category).strip(),
        "domain": str(domain).strip(),
        "description": str(description).strip(),
        "target_users": target_users,
        "main_problem": str(main_problem).strip(),
    }

    # --- Functional Requirements ---
    raw_func = data.get("functional")
    if not isinstance(raw_func, dict):
        raw_func = {}

    requested_features = normalize_string_list(
        raw_func.get("requested_features")
        or raw_func.get("features")
        or raw_func.get("core_features")
    )
    modules = normalize_functional_modules(raw_func.get("modules"))
    if not modules and requested_features:
        # Synthesize at least one valid module from requested features if LLM omitted modules
        modules = [{
            "name": "Core Operations",
            "description": "Core functional features and operational workflows.",
            "features": requested_features[:10],
        }]

    user_roles = normalize_string_list(
        raw_func.get("user_roles")
        or raw_func.get("roles")
        or raw_func.get("personas")
    )
    if not user_roles:
        user_roles = ["Administrator", "Standard User"]

    workflows = normalize_string_list(
        raw_func.get("workflows")
        or raw_func.get("processes")
        or raw_func.get("user_flows")
    )
    notifications_and_alerts = normalize_string_list(
        raw_func.get("notifications_and_alerts")
        or raw_func.get("alerts")
        or raw_func.get("notifications")
    )
    reports_and_dashboards = normalize_string_list(
        raw_func.get("reports_and_dashboards")
        or raw_func.get("reports")
        or raw_func.get("dashboards")
        or raw_func.get("analytics")
    )

    functional = {
        "requested_features": requested_features,
        "modules": modules,
        "user_roles": user_roles,
        "workflows": workflows,
        "notifications_and_alerts": notifications_and_alerts,
        "reports_and_dashboards": reports_and_dashboards,
    }

    # --- Non-Functional Requirements ---
    raw_non_func = data.get("non_functional")
    if not isinstance(raw_non_func, dict):
        raw_non_func = {}

    non_functional = {
        "security": normalize_string_list(raw_non_func.get("security")),
        "performance": normalize_string_list(raw_non_func.get("performance")),
        "scalability": normalize_string_list(raw_non_func.get("scalability")),
        "data_backup": normalize_string_list(
            raw_non_func.get("data_backup")
            or raw_non_func.get("backup")
            or raw_non_func.get("persistence")
        ),
        "usability": normalize_string_list(raw_non_func.get("usability")),
    }

    # --- Missing Info ---
    raw_missing = data.get("missing_info")
    if not isinstance(raw_missing, dict):
        raw_missing = {}

    missing_info = {
        "unclear_requirements": normalize_string_list(
            raw_missing.get("unclear_requirements")
            or raw_missing.get("unclear")
            or raw_missing.get("ambiguities")
        ),
        "missing_features": normalize_string_list(
            raw_missing.get("missing_features")
            or raw_missing.get("omitted_features")
        ),
        "assumptions": normalize_string_list(
            raw_missing.get("assumptions")
            or raw_missing.get("system_assumptions")
        ),
        "clarification_questions": normalize_string_list(
            raw_missing.get("clarification_questions")
            or raw_missing.get("questions")
        ),
    }

    return {
        "project_info": project_info,
        "functional": functional,
        "non_functional": non_functional,
        "missing_info": missing_info,
    }


def normalize_database_entities(val: Any) -> List[Dict[str, Any]]:
    """Normalize database entities for ArchitectureProposal."""
    if not val:
        return []

    entities: List[Dict[str, Any]] = []

    if isinstance(val, dict):
        for name, data in val.items():
            if isinstance(data, dict):
                entities.append({
                    "name": str(name).strip(),
                    "description": str(data.get("description", "")),
                    "fields": normalize_entity_fields(data.get("fields")),
                    "relationships": normalize_string_list(data.get("relationships")),
                })
            else:
                entities.append({
                    "name": str(name).strip(),
                    "description": str(data or ""),
                    "fields": [],
                    "relationships": [],
                })
        return entities

    if isinstance(val, list):
        for item in val:
            if isinstance(item, dict):
                name = item.get("name") or "Entity"
                entities.append({
                    "name": str(name).strip(),
                    "description": str(item.get("description", "")),
                    "fields": normalize_entity_fields(item.get("fields")),
                    "relationships": normalize_string_list(item.get("relationships")),
                })
            elif isinstance(item, str) and item.strip():
                entities.append({
                    "name": item.strip(),
                    "description": f"Entity representing {item.strip()}",
                    "fields": [],
                    "relationships": [],
                })
        return entities

    return entities


def normalize_entity_fields(val: Any) -> List[Dict[str, Any]]:
    """Normalize fields inside a database entity."""
    if not val:
        return []

    fields: List[Dict[str, Any]] = []

    if isinstance(val, dict):
        for fname, ftype in val.items():
            fields.append({
                "name": str(fname).strip(),
                "field_type": str(ftype).strip() if isinstance(ftype, str) else "string",
                "required": True,
                "description": "",
            })
        return fields

    if isinstance(val, list):
        for item in val:
            if isinstance(item, dict):
                fname = item.get("name") or "id"
                ftype = item.get("field_type") or item.get("type") or "string"
                fields.append({
                    "name": str(fname).strip(),
                    "field_type": str(ftype).strip(),
                    "required": bool(item.get("required", True)),
                    "description": str(item.get("description", "")),
                })
            elif isinstance(item, str) and item.strip():
                fields.append({
                    "name": item.strip(),
                    "field_type": "string",
                    "required": True,
                    "description": "",
                })
        return fields

    return fields


def normalize_architecture_proposal(data: Any, fallback_category: str = "") -> Dict[str, Any]:
    """
    Normalizes raw LLM output dict into a structure strictly conforming to
    ArchitectureProposal schema.
    """
    if not isinstance(data, dict):
        data = {}

    frontend_technology = data.get("frontend_technology") or "React 19 + Vite + Tailwind CSS"
    backend_technology = data.get("backend_technology") or "Python 3.13 + FastAPI"
    database_recommendation = data.get("database_recommendation") or "MongoDB (with local JSON store fallback)"
    ai_integration = data.get("ai_integration") or "Local LLM via Ollama"
    api_structure = data.get("api_structure") or f"RESTful router organization for {fallback_category or 'business application'}"
    auth_approach = data.get("auth_approach") or "JWT authentication with Role-Based Access Control (RBAC)"
    modules = normalize_string_list(data.get("modules"))
    suggested_folder_structure = normalize_string_list(data.get("suggested_folder_structure"))
    if not suggested_folder_structure:
        suggested_folder_structure = [
            "frontend/src/components/",
            "frontend/src/pages/",
            "frontend/src/services/",
            "backend/app/api/routes/",
            "backend/app/models/",
            "backend/app/services/",
        ]

    database_entities = normalize_database_entities(data.get("database_entities"))
    development_considerations = normalize_string_list(data.get("development_considerations"))

    return {
        "frontend_technology": str(frontend_technology).strip(),
        "backend_technology": str(backend_technology).strip(),
        "database_recommendation": str(database_recommendation).strip(),
        "ai_integration": str(ai_integration).strip(),
        "api_structure": str(api_structure).strip(),
        "auth_approach": str(auth_approach).strip(),
        "modules": modules,
        "suggested_folder_structure": suggested_folder_structure,
        "database_entities": database_entities,
        "development_considerations": development_considerations,
    }
