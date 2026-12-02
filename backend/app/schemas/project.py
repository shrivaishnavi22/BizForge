"""
Pydantic schemas for BizForge AI Project Requirements and Architecture.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Requirement Analysis Schemas
# ---------------------------------------------------------------------------

class ProjectInfo(BaseModel):
    project_name: str = Field(..., description="Name of the software project")
    category: str = Field(..., description="Software category, e.g., Inventory, CRM, Billing")
    domain: str = Field(default="", description="Business domain, e.g., Retail, Healthcare, Logistics")
    description: str = Field(..., description="Concise summary of the project")
    target_users: List[str] = Field(default_factory=list, description="Target end users and audience")
    main_problem: str = Field(..., description="Core business problem being addressed")


class FunctionalModule(BaseModel):
    name: str = Field(..., description="Module name, e.g., Product Catalog, Sales Orders")
    description: str = Field(..., description="Purpose and scope of this module")
    features: List[str] = Field(default_factory=list, description="Specific features inside this module")


class FunctionalRequirements(BaseModel):
    requested_features: List[str] = Field(default_factory=list, description="Explicit features requested by user")
    modules: List[FunctionalModule] = Field(default_factory=list, description="Decomposed software modules")
    user_roles: List[str] = Field(default_factory=list, description="Roles with distinct permissions")
    workflows: List[str] = Field(default_factory=list, description="Core business workflows")
    notifications_and_alerts: List[str] = Field(default_factory=list, description="System alerts and notifications")
    reports_and_dashboards: List[str] = Field(default_factory=list, description="Analytics and reporting views")


class NonFunctionalRequirements(BaseModel):
    security: List[str] = Field(default_factory=list, description="Security and access control expectations")
    performance: List[str] = Field(default_factory=list, description="Performance and latency benchmarks")
    scalability: List[str] = Field(default_factory=list, description="Growth and throughput considerations")
    data_backup: List[str] = Field(default_factory=list, description="Persistence and backup retention needs")
    usability: List[str] = Field(default_factory=list, description="UX/UI ease-of-use expectations")


class MissingInformation(BaseModel):
    unclear_requirements: List[str] = Field(default_factory=list, description="Ambiguous points needing clarification")
    missing_features: List[str] = Field(default_factory=list, description="Standard domain features not mentioned")
    assumptions: List[str] = Field(default_factory=list, description="Assumptions made by the AI analyzer")
    clarification_questions: List[str] = Field(default_factory=list, description="Direct questions for the user")


class RequirementAnalysis(BaseModel):
    project_info: ProjectInfo
    functional: FunctionalRequirements
    non_functional: NonFunctionalRequirements
    missing_info: MissingInformation


# ---------------------------------------------------------------------------
# Architecture Planner Schemas
# ---------------------------------------------------------------------------

class EntityField(BaseModel):
    name: str
    field_type: str
    required: bool = True
    description: str = ""


class DatabaseEntity(BaseModel):
    name: str
    description: str = ""
    fields: List[EntityField] = Field(default_factory=list)
    relationships: List[str] = Field(default_factory=list, description="e.g. Has many Items, Belongs to Supplier")


class ArchitectureProposal(BaseModel):
    frontend_technology: str = "React + Vite + Tailwind CSS"
    backend_technology: str = "Python + FastAPI"
    database_recommendation: str = "MongoDB"
    ai_integration: str = "Local LLM via Ollama"
    api_structure: str = Field(..., description="High-level API routing architecture (REST endpoints)")
    auth_approach: str = Field(..., description="Authentication & authorization strategy (e.g., JWT, Role-based)")
    modules: List[str] = Field(default_factory=list, description="Core technical modules")
    suggested_folder_structure: List[str] = Field(default_factory=list, description="Suggested tree/folder structure")
    database_entities: List[DatabaseEntity] = Field(default_factory=list, description="Primary database collections/entities")
    development_considerations: List[str] = Field(default_factory=list, description="Gotchas, local-first tradeoffs, offline tips")


# ---------------------------------------------------------------------------
# Complete Project Plan (Persistent Record)
# ---------------------------------------------------------------------------

class ProjectPlan(BaseModel):
    id: str
    project_name: str
    category: str
    original_description: str
    analysis: Optional[RequirementAnalysis] = None
    architecture: Optional[ArchitectureProposal] = None
    approval_status: str = Field(
        default="draft",
        description="Lifecycle status: 'draft', 'analyzed', 'planned', 'approved'"
    )
    owner_id: Optional[str] = Field(
        default=None,
        description="User ID of the project owner (enforces RBAC & IDOR protection)"
    )
    model_used: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ---------------------------------------------------------------------------
# API Request & Response Schemas
# ---------------------------------------------------------------------------

class AnalyzeRequirementsRequest(BaseModel):
    project_name: Optional[str] = None
    category: Optional[str] = "General Business Software"
    description: str = Field(..., min_length=10, description="User requirement description in natural language")
    model_name: Optional[str] = None


class GenerateArchitectureRequest(BaseModel):
    project_id: Optional[str] = None
    project_name: str
    category: str
    description: str
    analysis: RequirementAnalysis
    model_name: Optional[str] = None


class ProjectPlanUpdateRequest(BaseModel):
    project_name: Optional[str] = None
    category: Optional[str] = None
    original_description: Optional[str] = None
    analysis: Optional[RequirementAnalysis] = None
    architecture: Optional[ArchitectureProposal] = None


class ApproveProjectRequest(BaseModel):
    notes: Optional[str] = None
