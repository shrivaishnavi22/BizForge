"""
Project requirements and architecture management API routes.
"""
from __future__ import annotations

import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse

from app.api.deps import check_project_ownership, get_optional_current_user
from app.schemas.project import (
    AnalyzeRequirementsRequest,
    ApproveProjectRequest,
    GenerateArchitectureRequest,
    ProjectPlan,
    ProjectPlanUpdateRequest,
)
from app.schemas.user import UserInDB
from app.services.llm_analysis_service import llm_analysis_service
from app.services.storage_service import storage_service

router = APIRouter()


@router.post("/analyze")
async def analyze_requirements(
    payload: AnalyzeRequirementsRequest,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """
    Step 1 & 2: Analyze user's raw software requirement description with Ollama.
    Creates an initial draft project in storage and returns the structured analysis.
    """
    analysis, model_used, error_msg = await llm_analysis_service.analyze_requirements(
        description=payload.description,
        category=payload.category or "General Business Software",
        project_name=payload.project_name or "",
        model_name=payload.model_name,
    )

    if error_msg or not analysis:
        is_timeout = "timed out" in (error_msg or "").lower()
        suggestion = (
            "The model took longer than expected to analyze this prompt on local hardware. You can increase OLLAMA_TIMEOUT in configuration or retry."
            if is_timeout
            else "Check if Ollama is running and a lightweight model is pulled (e.g., 'ollama pull qwen2.5-coder:1.5b')."
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "message": "AI Requirement Analysis failed.",
                "reason": error_msg,
                "suggestion": suggestion,
            },
        )

    # Create persistent project plan in 'analyzed' status
    project_id = str(uuid.uuid4())[:8]
    owner_id = current_user.id if current_user else "usr_admin_default"
    project = ProjectPlan(
        id=project_id,
        project_name=analysis.project_info.project_name,
        category=payload.category or analysis.project_info.category,
        original_description=payload.description,
        analysis=analysis,
        architecture=None,
        approval_status="analyzed",
        owner_id=owner_id,
        model_used=model_used,
    )
    saved = storage_service.save_project(project)

    return JSONResponse(
        content={
            "status": "success",
            "message": "Requirements analyzed successfully",
            "data": saved.model_dump(),
        }
    )


@router.post("/architecture")
async def generate_architecture(
    payload: GenerateArchitectureRequest,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """
    Step 3: Generate technical architecture proposal from analyzed requirements.
    Updates the existing project or creates a new one.
    """
    architecture, model_used, error_msg = await llm_analysis_service.generate_architecture(
        analysis=payload.analysis,
        category=payload.category,
        description=payload.description,
        model_name=payload.model_name,
    )

    if error_msg or not architecture:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "message": "Architecture generation failed.",
                "reason": error_msg,
                "suggestion": "Ensure Ollama has sufficient memory and model is responsive.",
            },
        )

    # Update or persist project plan
    project_id = payload.project_id or str(uuid.uuid4())[:8]
    existing = storage_service.get_project(project_id)
    if existing:
        check_project_ownership(existing.owner_id, current_user)
        existing.architecture = architecture
        existing.approval_status = "planned"
        if model_used:
            existing.model_used = model_used
        saved = storage_service.save_project(existing)
    else:
        owner_id = current_user.id if current_user else "usr_admin_default"
        new_project = ProjectPlan(
            id=project_id,
            project_name=payload.project_name,
            category=payload.category,
            original_description=payload.description,
            analysis=payload.analysis,
            architecture=architecture,
            approval_status="planned",
            owner_id=owner_id,
            model_used=model_used,
        )
        saved = storage_service.save_project(new_project)

    return JSONResponse(
        content={
            "status": "success",
            "message": "Architecture proposal generated successfully",
            "data": saved.model_dump(),
        }
    )


@router.get("/stats")
async def get_project_stats(
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """Return aggregate statistics for the dashboard (total, by status, by category, recent)."""
    owner_id = current_user.id if (current_user and current_user.role != "admin") else None
    stats = storage_service.get_project_stats(owner_id=owner_id)
    return JSONResponse(content={"status": "success", "data": stats})


@router.get("")
async def list_projects(
    category: Optional[str] = Query(None, description="Filter by category substring"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by approval_status"),
    search: Optional[str] = Query(None, description="Search by name or description"),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """Retrieve all saved project plans with optional filtering and search."""
    # Standard user can only list their own projects
    owner_id = current_user.id if (current_user and current_user.role != "admin") else None
    projects = storage_service.list_projects(
        category=category,
        status=status_filter,
        search=search,
        owner_id=owner_id,
    )
    return JSONResponse(
        content={
            "status": "success",
            "data": [p.model_dump() for p in projects],
            "count": len(projects),
        }
    )


@router.get("/{project_id}")
async def get_project(
    project_id: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """Retrieve a single project plan by ID."""
    project = storage_service.get_project(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project plan with ID '{project_id}' not found.",
        )
    check_project_ownership(project.owner_id, current_user)
    return JSONResponse(content={"status": "success", "data": project.model_dump()})


@router.put("/{project_id}")
async def update_project(
    project_id: str,
    payload: ProjectPlanUpdateRequest,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """
    Allow user to edit requirements, project name, or architecture before approving.
    """
    project = storage_service.get_project(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project plan with ID '{project_id}' not found.",
        )
    check_project_ownership(project.owner_id, current_user)

    if payload.project_name is not None:
        project.project_name = payload.project_name
    if payload.category is not None:
        project.category = payload.category
    if payload.original_description is not None:
        project.original_description = payload.original_description
    if payload.analysis is not None:
        project.analysis = payload.analysis
    if payload.architecture is not None:
        project.architecture = payload.architecture

    saved = storage_service.save_project(project)
    return JSONResponse(
        content={
            "status": "success",
            "message": "Project plan updated successfully",
            "data": saved.model_dump(),
        }
    )


@router.post("/{project_id}/approve")
async def approve_project(
    project_id: str,
    payload: ApproveProjectRequest | None = None,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """
    Explicit human approval step. Marks the project plan as approved and locks it ready for Phase 3 code generation.
    """
    project = storage_service.get_project(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project plan with ID '{project_id}' not found.",
        )
    check_project_ownership(project.owner_id, current_user)

    if not project.architecture or not project.analysis:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot approve a project plan without both requirement analysis and architecture proposal.",
        )

    project.approval_status = "approved"
    saved = storage_service.save_project(project)

    return JSONResponse(
        content={
            "status": "success",
            "message": f"Project '{project.project_name}' successfully approved and ready for Phase 3 generation.",
            "data": saved.model_dump(),
        }
    )


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
) -> JSONResponse:
    """Delete a saved project plan."""
    project = storage_service.get_project(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project plan with ID '{project_id}' not found.",
        )
    check_project_ownership(project.owner_id, current_user)

    storage_service.delete_project(project_id)
    return JSONResponse(
        content={
            "status": "success",
            "message": f"Project plan '{project_id}' deleted successfully.",
        }
    )
