"""
AI Requirements Analyzer and Architecture Planning Service.
Coordinates prompts with Ollama, sanitizes JSON, handles repair/retries,
and validates models using Pydantic.
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional, Tuple

from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.project import (
    ArchitectureProposal,
    RequirementAnalysis,
)
from app.services.ollama_service import ollama_service
from app.services.schema_normalizer import (
    normalize_architecture_proposal,
    normalize_requirement_analysis,
)


def _extract_json_block(text: str) -> str:
    """Extract and clean raw JSON from LLM output, handling markdown code fences."""
    cleaned = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", cleaned, re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()
    return cleaned


def _attempt_json_repair(raw: str) -> Optional[Dict[str, Any]]:
    """
    Attempt safe heuristics to parse JSON that has minor formatting issues
    (e.g., trailing commas, python None/True/False, single quotes).
    """
    cleaned = _extract_json_block(raw)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Heuristic 1: Remove trailing commas before } or ]
    fixed = re.sub(r",\s*([\]}])", r"\1", cleaned)
    try:
        return json.loads(fixed)
    except json.JSONDecodeError:
        pass

    # Heuristic 2: Replace single quotes with double quotes
    fixed_quotes = re.sub(r"'([^']*)'", r'"\1"', fixed)
    try:
        return json.loads(fixed_quotes)
    except json.JSONDecodeError:
        pass

    # Heuristic 3: Python boolean/None to JSON
    fixed_py = (
        fixed.replace("None", "null")
        .replace("True", "true")
        .replace("False", "false")
    )
    try:
        return json.loads(fixed_py)
    except json.JSONDecodeError:
        return None


class LLMAnalysisService:
    """Handles prompt construction, inference, JSON parsing and Pydantic validation."""

    async def analyze_requirements(
        self,
        description: str,
        category: str = "General Business Software",
        project_name: str = "",
        model_name: str | None = None,
    ) -> Tuple[RequirementAnalysis | None, str | None, str | None]:
        """
        Analyze user's plain-text business requirements into a structured breakdown.
        Returns: (RequirementAnalysis or None, model_used, error_message or None)
        """
        system_prompt = (
            "You are an expert enterprise business software architect and requirements engineer. "
            "Your task is to analyze the user's natural language software description and return "
            "a comprehensive, strictly formatted JSON document.\n"
            "CRITICAL RULES:\n"
            "1. Output ONLY valid JSON matching the exact schema requested. No markdown fences, no conversational prose.\n"
            "2. EXACT DATA TYPES REQUIRED:\n"
            "   - 'target_users': Array of strings (e.g. [\"Customers\", \"Administrators\"]). NEVER a single string.\n"
            "   - 'modules': Array of objects where each object has 'name' (string), 'description' (string), and 'features' (array of strings).\n"
            "     NEVER return an array of strings for 'modules'.\n"
            "   - 'security', 'performance', 'scalability', 'data_backup', 'usability': Array of strings (e.g. [\"JWT authentication\"]).\n"
            "     NEVER return a dictionary/object or single string.\n"
            "   - 'unclear_requirements', 'missing_features', 'assumptions', 'clarification_questions': Array of strings.\n"
            "3. Distinguish clearly between what the user explicitly requested vs your own recommendations.\n"
            "4. Identify missing domain features, unclear requirements, and critical questions that must be clarified.\n"
            "5. Do NOT hallucinate paid third-party dependencies. Prioritize modular local-first architecture."
        )

        prompt = f"""Analyze the following business software requirements and produce a structured JSON object conforming strictly to the requested schema and data types.

User Software Category: {category}
User Project Name: {project_name or 'Unspecified'}
User Description:
\"\"\"{description}\"\"\"

Return a JSON object conforming exactly to this schema:
{{
  "project_info": {{
    "project_name": "{project_name or 'Inferred Concise Project Name'}",
    "category": "{category}",
    "domain": "e.g. Retail, Healthcare, Logistics, etc.",
    "description": "2-3 sentence executive summary of the system",
    "target_users": ["Primary User Persona", "Administrative User Persona"],
    "main_problem": "Primary business bottleneck or operational problem solved"
  }},
  "functional": {{
    "requested_features": ["Feature explicitly mentioned in description"],
    "modules": [
      {{
        "name": "Core Module Name",
        "description": "Scope and purpose of this module",
        "features": ["Module feature 1", "Module feature 2"]
      }}
    ],
    "user_roles": ["Administrator", "Staff", "Customer"],
    "workflows": ["Step 1 to Step N operational workflow"],
    "notifications_and_alerts": ["Triggered notification or alert"],
    "reports_and_dashboards": ["Analytics, summaries, or dashboards"]
  }},
  "non_functional": {{
    "security": ["Bcrypt password hashing", "Role-based access control (RBAC)", "JWT token session handling"],
    "performance": ["Sub-second UI response time", "Optimized database queries"],
    "scalability": ["Modular component structure", "Scalable data models"],
    "data_backup": ["Atomic local persistence", "Automated JSON/Database backup"],
    "usability": ["Responsive UI", "Intuitive navigation"]
  }},
  "missing_info": {{
    "unclear_requirements": ["Ambiguities detected in user description"],
    "missing_features": ["Standard industry features omitted from description"],
    "assumptions": ["Key operational assumptions made during analysis"],
    "clarification_questions": ["Questions the business owner should clarify"]
  }}
}}
"""

        settings = get_settings()
        base_timeout = getattr(settings, "ollama_timeout", 300)
        effective_timeout = max(base_timeout, 300 if len(description) > 3000 else 180)

        res = await ollama_service.generate_completion(
            prompt=prompt,
            system_prompt=system_prompt,
            model=model_name,
            json_format=True,
            temperature=0.1,
            timeout=effective_timeout,
        )

        if not res["success"]:
            return None, None, res["error"]

        raw_response = res["response"]
        parsed_dict = _attempt_json_repair(raw_response)

        # Retry once with a simplified structured prompt if JSON parsing failed completely
        if not parsed_dict:
            retry_prompt = (
                f"Convert the following description into pure JSON format without markdown:\n"
                f"Description: {description}\n"
                f"Category: {category}\n"
                f"Provide fields: project_info (project_name, category, domain, description, target_users, main_problem), "
                f"functional (requested_features, modules, user_roles, workflows, notifications_and_alerts, reports_and_dashboards), "
                f"non_functional (security, performance, scalability, data_backup, usability), "
                f"missing_info (unclear_requirements, missing_features, assumptions, clarification_questions)."
            )
            retry_res = await ollama_service.generate_completion(
                prompt=retry_prompt,
                system_prompt="Return ONLY valid JSON. No conversational text.",
                model=model_name,
                json_format=True,
                temperature=0.0,
                timeout=max(120, int(effective_timeout * 0.6)),
            )
            if retry_res["success"]:
                parsed_dict = _attempt_json_repair(retry_res["response"])

        if not parsed_dict:
            return (
                None,
                res.get("model_used"),
                f"Failed to parse AI output into valid requirement schema. Model output was not valid JSON: {raw_response[:200]}...",
            )

        try:
            normalized_dict = normalize_requirement_analysis(
                parsed_dict,
                fallback_description=description,
                fallback_category=category,
                fallback_project_name=project_name,
            )
            analysis = RequirementAnalysis(**normalized_dict)
            return analysis, res.get("model_used"), None
        except ValidationError as val_err:
            err_details = "; ".join(f"{'.'.join(str(l) for l in e['loc'])}: {e['msg']}" for e in val_err.errors())
            return (
                None,
                res.get("model_used"),
                f"Schema validation error on AI output ({len(val_err.errors())} issues): {err_details}",
            )
        except Exception as exc:
            return (
                None,
                res.get("model_used"),
                f"Schema validation error on AI output: {str(exc)}",
            )

    async def generate_architecture(
        self,
        analysis: RequirementAnalysis,
        category: str,
        description: str,
        model_name: str | None = None,
    ) -> Tuple[ArchitectureProposal | None, str | None, str | None]:
        """
        Generate technical architecture plan based on approved requirements.
        Returns: (ArchitectureProposal or None, model_used, error_message or None)
        """
        system_prompt = (
            "You are a principal software architect. Your task is to design a robust, clean technical "
            "architecture for a local-first business application based on analyzed requirements.\n"
            "Default technical stack preferred:\n"
            "- Frontend: React 19 + Vite + Tailwind CSS\n"
            "- Backend: Python 3.13 + FastAPI\n"
            "- Database: MongoDB (with local DocumentStore fallback)\n"
            "- AI Integration: Local LLM via Ollama\n"
            "Return strictly valid JSON conforming to the requested schema. No markdown, no prose."
        )

        analysis_json = analysis.model_dump_json(indent=2)
        prompt = f"""Based on the following approved business requirement analysis, create a detailed technical architecture proposal.

Application Context:
Category: {category}
Original Description: {description}

Approved Requirements Breakdown:
{analysis_json}

Produce a JSON object conforming exactly to this schema:
{{
  "frontend_technology": "React 19 + Vite + Tailwind CSS",
  "backend_technology": "Python 3.13 + FastAPI",
  "database_recommendation": "MongoDB (with local JSON store fallback)",
  "ai_integration": "Local LLM via Ollama API",
  "api_structure": "Concise summary of RESTful router organization (/api/v1/auth, etc.)",
  "auth_approach": "JWT authentication with Role-Based Access Control (RBAC)",
  "modules": ["Backend & frontend architectural modules tailored to this software type"],
  "suggested_folder_structure": [
    "frontend/src/components/",
    "frontend/src/pages/",
    "frontend/src/services/",
    "backend/app/api/routes/",
    "backend/app/models/",
    "backend/app/services/"
  ],
  "database_entities": [
    {{
      "name": "EntityName",
      "description": "What this entity represents",
      "fields": [
        {{"name": "id", "field_type": "string", "required": true, "description": "Unique identifier"}},
        {{"name": "field_name", "field_type": "string", "required": true, "description": "Field summary"}}
      ],
      "relationships": ["Has many Items", "Belongs to User"]
    }}
  ],
  "development_considerations": [
    "Key architectural notes, indexes for performance, transaction handling, or offline resilience"
  ]
}}
"""

        settings = get_settings()
        base_timeout = getattr(settings, "ollama_timeout", 300)
        effective_timeout = max(base_timeout, 240)

        res = await ollama_service.generate_completion(
            prompt=prompt,
            system_prompt=system_prompt,
            model=model_name,
            json_format=True,
            temperature=0.1,
            timeout=effective_timeout,
        )

        if not res["success"]:
            return None, None, res["error"]

        raw_response = res["response"]
        parsed_dict = _attempt_json_repair(raw_response)

        # Retry once if needed
        if not parsed_dict:
            retry_res = await ollama_service.generate_completion(
                prompt=f"Generate architecture JSON for {category} application with fields: frontend_technology, backend_technology, database_recommendation, ai_integration, api_structure, auth_approach, modules, suggested_folder_structure, database_entities, development_considerations.",
                system_prompt="Return ONLY valid JSON. No conversational text.",
                model=model_name,
                json_format=True,
                temperature=0.0,
                timeout=max(120, int(effective_timeout * 0.6)),
            )
            if retry_res["success"]:
                parsed_dict = _attempt_json_repair(retry_res["response"])

        if not parsed_dict:
            return (
                None,
                res.get("model_used"),
                f"Failed to parse AI architecture output into schema. Model response was not valid JSON.",
            )

        try:
            normalized_dict = normalize_architecture_proposal(parsed_dict, fallback_category=category)
            architecture = ArchitectureProposal(**normalized_dict)
            return architecture, res.get("model_used"), None
        except ValidationError as val_err:
            err_details = "; ".join(f"{'.'.join(str(l) for l in e['loc'])}: {e['msg']}" for e in val_err.errors())
            return (
                None,
                res.get("model_used"),
                f"Schema validation error on AI architecture ({len(val_err.errors())} issues): {err_details}",
            )
        except Exception as exc:
            return (
                None,
                res.get("model_used"),
                f"Failed to validate AI architecture schema: {str(exc)}",
            )


# Singleton instance
llm_analysis_service = LLMAnalysisService()
