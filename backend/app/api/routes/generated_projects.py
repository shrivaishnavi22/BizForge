"""
API Routes for Generated Projects Management & ZIP Downloads.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse, Response, StreamingResponse
from pydantic import BaseModel

from app.api.deps import check_slug_ownership, get_optional_current_user
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.launcher import process_manager
from app.schemas.user import UserInDB

router = APIRouter()


class LaunchRequest(BaseModel):
    port: Optional[int] = 8010


@router.get("")
def list_generated_projects():
    """List all generated applications on disk."""
    projects = file_manager.list_all_generated_projects()
    for p in projects:
        st = process_manager.get_status(p["slug"])
        p["is_running"] = st.get("running", False)
        p["backend_port"] = st.get("port")
        p["frontend_port"] = st.get("frontend_port")
        p["status"] = st.get("status")
    return JSONResponse(content={"status": "success", "data": projects, "count": len(projects)})


@router.get("/{project_slug}")
def get_generated_project_details(
    project_slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Retrieve file structure and metadata for a specific generated application."""
    clean_slug = sanitize_project_name(project_slug)
    check_slug_ownership(clean_slug, current_user)
    files = file_manager.list_project_files(clean_slug)
    if not files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generated project '{project_slug}' not found on disk.",
        )

    tree = file_manager.get_file_tree(clean_slug)
    return JSONResponse(
        content={
            "status": "success",
            "data": {
                "slug": clean_slug,
                "file_count": len(files),
                "files": files,
                "tree": tree,
            },
        }
    )


@router.get("/{project_slug}/file")
def get_generated_file_content(
    project_slug: str,
    path: str = Query(...),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Read contents of a specific file inside a generated project."""
    clean_slug = sanitize_project_name(project_slug)
    check_slug_ownership(clean_slug, current_user)
    content = file_manager.read_file(clean_slug, path)
    if content is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{path}' in project '{project_slug}' not found.",
        )

    return JSONResponse(
        content={
            "status": "success",
            "data": {
                "path": path,
                "content": content,
            },
        }
    )


@router.get("/{project_slug}/download")
def download_generated_project_zip(
    project_slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Download the complete generated application as a ZIP archive."""
    clean_slug = sanitize_project_name(project_slug)
    check_slug_ownership(clean_slug, current_user)
    try:
        buffer = file_manager.create_zip_archive(clean_slug)
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generated project '{project_slug}' not found.",
        )

    filename = f"{clean_slug}.zip"
    return StreamingResponse(
        buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/{project_slug}/launch")
def launch_project(
    project_slug: str,
    payload: LaunchRequest = LaunchRequest(),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Safely start the generated application on local ports."""
    clean_slug = sanitize_project_name(project_slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generated project '{project_slug}' not found on disk.",
        )

    port = payload.port or 8010
    res = process_manager.launch_backend(clean_slug, port=port)
    if not res.get("success"):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=res.get("error"))

    return JSONResponse(content={"status": "success", "data": res})


@router.post("/{project_slug}/stop")
def stop_project(
    project_slug: str,
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Stop the running instance of the generated application."""
    clean_slug = sanitize_project_name(project_slug)
    check_slug_ownership(clean_slug, current_user)
    res = process_manager.stop_project(clean_slug)
    return JSONResponse(content={"status": "success", "data": res})


@router.post("/{project_slug}/restart")
def restart_project(
    project_slug: str,
    payload: LaunchRequest = LaunchRequest(),
    current_user: Optional[UserInDB] = Depends(get_optional_current_user),
):
    """Restart the running instance of the generated application."""
    clean_slug = sanitize_project_name(project_slug)
    check_slug_ownership(clean_slug, current_user)
    if not file_manager.project_exists(clean_slug):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generated project '{project_slug}' not found on disk.",
        )
    port = payload.port or 8010
    res = process_manager.restart_project(clean_slug, port=port)
    if not res.get("success"):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=res.get("error"))
    return JSONResponse(content={"status": "success", "data": res})


@router.get("/{project_slug}/app-status")
def get_project_app_status(project_slug: str):
    """Probe whether the generated app is running on its port."""
    clean_slug = sanitize_project_name(project_slug)
    status_info = process_manager.get_status(clean_slug)
    return JSONResponse(content={"status": "success", "data": status_info})

