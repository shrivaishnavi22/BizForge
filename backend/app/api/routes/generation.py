"""
API Routes for BizForge AI Software Generation Engine.
Endpoints for starting code generation, tracking 7-stage progress,
streaming logs, viewing files, launching apps, and downloading ZIPs.
"""
from __future__ import annotations

from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel, Field

from app.api.deps import check_project_ownership, check_slug_ownership, get_optional_current_user
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.generator import generation_service
from app.generation.launcher import process_manager
from app.schemas.user import UserInDB
from app.services.storage_service import storage_service

router = APIRouter()


class StartGenerationRequest(BaseModel):
    project_id: str = Field(..., description="ID of the approved project plan")


class LaunchRequest(BaseModel):
    port: Optional[int] = 8010


@router.post("/start")
def start_generation(
    payload: StartGenerationRequest,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """
    Initiate code generation for an approved project plan.
    Runs asynchronously in the background.
    """
    project = storage_service.get_project(payload.project_id)
    if project:
        check_project_ownership(project.owner_id, current_user)
    try:
        job = generation_service.start_generation(payload.project_id)
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={
                "status": "success",
                "message": f"Code generation initiated for project '{job.project_name}'.",
                "data": job.to_dict(),
            },
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start generation: {str(e)}",
        )


@router.get("/{generation_id}/status")
def get_generation_status(generation_id: str):
    """Retrieve current generation stage, progress percentage, and status."""
    job = generation_service.get_job(generation_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job '{generation_id}' not found.")
    return JSONResponse(content={"status": "success", "data": job.to_dict()})


@router.get("/{generation_id}/logs")
def get_generation_logs(
    generation_id: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve all log entries for a generation job."""
    job = generation_service.get_job(generation_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job '{generation_id}' not found.")
    slug = job.slug if job else sanitize_project_name(generation_id)
    check_slug_ownership(slug, current_user)
    return JSONResponse(content={"status": "success", "data": job.logs})


@router.get("/{generation_id}/files")
def get_generation_files(
    generation_id: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve generated file structure and hierarchical tree."""
    job = generation_service.get_job(generation_id)
    slug = job.slug if job else sanitize_project_name(generation_id)
    if not job and not file_manager.project_exists(slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job or project '{generation_id}' not found.")
    check_slug_ownership(slug, current_user)

    tree = file_manager.get_file_tree(slug)
    files = file_manager.list_project_files(slug)
    return JSONResponse(
        content={
            "status": "success",
            "data": {
                "slug": slug,
                "tree": tree,
                "files": files,
                "total_files": len(files),
            },
        }
    )


@router.post("/{generation_id}/retry")
def retry_generation(generation_id: str):
    """Retry a failed generation job."""
    try:
        new_job = generation_service.retry_generation(generation_id)
        return JSONResponse(
            content={
                "status": "success",
                "message": f"Generation retried as job '{new_job.job_id}'.",
                "data": new_job.to_dict(),
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/{generation_id}/validate")
def validate_generation(generation_id: str):
    """Re-run syntax and structure validation on the generated project files."""
    job = generation_service.get_job(generation_id)
    slug = job.slug if job else generation_id
    val_res = generation_service.validate_project(slug)
    return JSONResponse(content={"status": "success", "data": val_res})


@router.post("/{generation_id}/launch")
def launch_generated_app(
    generation_id: str,
    payload: LaunchRequest = LaunchRequest(),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Safely start the generated application on local ports."""
    job = generation_service.get_job(generation_id)
    slug = job.slug if job else sanitize_project_name(generation_id)
    if not job and not file_manager.project_exists(slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job or project '{generation_id}' not found.")
    check_slug_ownership(slug, current_user)

    port = payload.port or 8010
    res = process_manager.launch_backend(slug, port=port)
    if not res.get("success"):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=res.get("error"))

    return JSONResponse(content={"status": "success", "data": res})


@router.post("/{generation_id}/stop")
def stop_generated_app(
    generation_id: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Stop the running instance of the generated application."""
    job = generation_service.get_job(generation_id)
    slug = job.slug if job else sanitize_project_name(generation_id)
    if not job and not file_manager.project_exists(slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job or project '{generation_id}' not found.")
    check_slug_ownership(slug, current_user)

    res = process_manager.stop_project(slug)
    return JSONResponse(content={"status": "success", "data": res})


@router.post("/{generation_id}/restart")
def restart_generated_app(
    generation_id: str,
    payload: LaunchRequest = LaunchRequest(),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Restart the running instance of the generated application."""
    job = generation_service.get_job(generation_id)
    slug = job.slug if job else sanitize_project_name(generation_id)
    if not job and not file_manager.project_exists(slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job or project '{generation_id}' not found.")
    check_slug_ownership(slug, current_user)

    port = payload.port or 8010
    res = process_manager.restart_project(slug, port=port)
    if not res.get("success"):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=res.get("error"))
    return JSONResponse(content={"status": "success", "data": res})


@router.get("/{generation_id}/app-status")
def get_app_status(generation_id: str):
    """Probe whether the generated app is running on its port."""
    job = generation_service.get_job(generation_id)
    slug = job.slug if job else sanitize_project_name(generation_id)
    if not job and not file_manager.project_exists(slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Generation job or project '{generation_id}' not found.")

    status_info = process_manager.get_status(slug)
    return JSONResponse(content={"status": "success", "data": status_info})

