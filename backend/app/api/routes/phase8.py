"""
API Routes for BizForge AI Phase 8.
Autonomous Error Detection, Safe Auto-Fixing, Dependency Auditing,
Log Management, and Validated Application Launching.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.deps import check_slug_ownership, get_optional_current_user
from app.generation.auto_fixer import auto_fixer
from app.generation.dependency_manager import dependency_manager
from app.generation.error_detector import error_detector
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.launcher import process_manager
from app.generation.log_manager import log_manager
from app.schemas.phase8 import PatchProposal
from app.schemas.user import UserInDB

router = APIRouter()


class ApplyPatchRequest(BaseModel):
    patch: PatchProposal


class LaunchValidatedRequest(BaseModel):
    port: Optional[int] = 8010
    auto_install_deps: Optional[bool] = True


class AutoFixRequest(BaseModel):
    require_approval: Optional[bool] = True


@router.get("/{slug}/validate")
def validate_project(
    slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Run full static and dependency error detection suite for a project."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    res = error_detector.run_full_validation(clean_slug)
    return JSONResponse(content={"status": "success", "data": res})


@router.get("/{slug}/errors")
def get_project_errors(
    slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve cached errors from the most recent validation."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    val_path = file_manager.get_project_dir(clean_slug) / ".validation.json"
    if not val_path.exists():
        # Run fresh validation
        res = error_detector.run_full_validation(clean_slug)
    else:
        try:
            import json
            with open(val_path, "r", encoding="utf-8") as f:
                res = json.load(f)
        except Exception:
            res = error_detector.run_full_validation(clean_slug)

    return JSONResponse(content={"status": "success", "data": res})


@router.get("/{slug}/dependencies")
def get_dependency_status(
    slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Audit Python and Node dependency health."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    dep_status = dependency_manager.get_dependency_status(clean_slug)
    return JSONResponse(content={"status": "success", "data": dep_status.to_dict()})


@router.post("/{slug}/autofix")
def run_autofix(
    slug: str,
    payload: AutoFixRequest = AutoFixRequest(),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Execute safe auto-fix pipeline with deterministic repairs and AI patch proposals."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    res = auto_fixer.run_auto_fix_pipeline(clean_slug, require_approval=payload.require_approval)
    return JSONResponse(content={"status": "success", "data": res})


@router.post("/{slug}/apply-patch")
def apply_patch(
    slug: str,
    payload: ApplyPatchRequest,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Apply an approved AI or deterministic patch with safety checks and backup."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    res = auto_fixer.apply_patch(clean_slug, payload.patch)
    if not res.get("success"):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST if "Security Block" in str(res.get("error")) else status.HTTP_200_OK,
            content={"status": "error" if "Security Block" in str(res.get("error")) else "partial", "data": res},
        )
    return JSONResponse(content={"status": "success", "data": res})


@router.get("/{slug}/repair-history")
def get_repair_history(
    slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve full history of repair attempts and backups."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    history = log_manager.get_repair_history(clean_slug)
    return JSONResponse(content={"status": "success", "data": history.to_dict()})


@router.get("/{slug}/logs/{log_type}")
def get_project_log(
    slug: str,
    log_type: str,
    lines: int = Query(default=300, ge=1, le=2000),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve sanitized logs (backend, frontend, deps, validation, runtime)."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    log_content = log_manager.read_log(clean_slug, log_type, max_lines=lines)
    return JSONResponse(
        content={
            "status": "success",
            "data": {
                "project_name": clean_slug,
                "log_type": log_type,
                "lines": lines,
                "content": log_content,
            },
        }
    )


@router.get("/{slug}/detailed-status")
def get_detailed_status(
    slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve enhanced Phase 8 status with detailed lifecycle state and error counts."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    details = process_manager.get_detailed_status(clean_slug)
    return JSONResponse(content={"status": "success", "data": details})


@router.post("/{slug}/launch-validated")
def launch_validated(
    slug: str,
    payload: LaunchValidatedRequest = LaunchValidatedRequest(),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Safely start the generated application with pre-flight dependency & validation checks."""
    clean_slug = sanitize_project_name(slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Project '{slug}' not found.")

    port = payload.port or 8010
    auto_install = payload.auto_install_deps if payload.auto_install_deps is not None else True
    res = process_manager.launch_with_validation(clean_slug, port=port, auto_install_deps=auto_install)

    if not res.get("success"):
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"status": "error", "data": res},
        )
    return JSONResponse(content={"status": "success", "data": res})

