"""
Generation Job Orchestrator for BizForge AI.
Handles asynchronous background execution of software generation tasks,
status tracking, log streaming, and error reporting.
"""
from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.project_builder import STAGES, project_builder
from app.generation.validation import code_validator
from app.generation.template_engine import template_engine
from app.services.storage_service import storage_service


class GenerationJob:
    """State of an individual code generation run."""

    def __init__(self, job_id: str, project_id: str, project_plan: Dict[str, Any]) -> None:
        self.job_id = job_id
        self.project_id = project_id
        self.project_name = project_plan.get("project_name", "Smart Inventory Manager")
        self.slug = sanitize_project_name(self.project_name)
        self.project_plan = project_plan
        self.status = "queued"  # "queued", "running", "completed", "failed"
        self.current_stage = "preparing_project"
        self.stage_message = "Generation job queued..."
        self.progress = 5
        self.logs: List[Dict[str, str]] = []
        self.error: Optional[str] = None
        self.result: Optional[Dict[str, Any]] = None
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def add_log(self, message: str) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).strftime("%H:%M:%S"),
            "message": message,
        }
        self.logs.append(entry)
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "job_id": self.job_id,
            "project_id": self.project_id,
            "project_name": self.project_name,
            "slug": self.slug,
            "status": self.status,
            "current_stage": self.current_stage,
            "stage_message": self.stage_message,
            "progress": self.progress,
            "error": self.error,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "result": self.result,
        }


class GenerationService:
    """Manages generation jobs."""

    def __init__(self) -> None:
        self._jobs: Dict[str, GenerationJob] = {}
        self._lock = threading.Lock()

    def start_generation(self, project_id: str) -> GenerationJob:
        """Start an asynchronous code generation job from an approved project plan."""
        project = storage_service.get_project(project_id)
        if not project:
            raise ValueError(f"Project plan with ID '{project_id}' not found.")

        if project.approval_status != "approved":
            raise ValueError(
                f"Project '{project.project_name}' is in status '{project.approval_status}'. "
                "Explicit human approval is required before code generation."
            )

        job_id = "gen-" + str(uuid.uuid4())[:8]
        job = GenerationJob(job_id=job_id, project_id=project_id, project_plan=project.model_dump())

        with self._lock:
            self._jobs[job_id] = job

        # Launch background thread
        thread = threading.Thread(target=self._run_job_worker, args=(job,), daemon=True)
        thread.start()

        return job

    def _run_job_worker(self, job: GenerationJob) -> None:
        """Background worker executing the 7 stages of project generation."""
        job.status = "running"
        job.add_log(f"Job {job.job_id} started processing for '{job.project_name}'")

        def _on_stage(stage_id: str, progress: int, msg: str) -> None:
            job.current_stage = stage_id
            job.progress = progress
            job.stage_message = msg

        def _on_log(msg: str) -> None:
            job.add_log(msg)

        try:
            result = project_builder.build_project(
                project_plan=job.project_plan,
                on_stage_change=_on_stage,
                on_log=_on_log,
            )
            if result and "slug" in result:
                job.slug = result["slug"]
            job.status = "completed"
            job.progress = 100
            job.stage_message = "Software generation completed successfully!"
            job.result = result
            job.add_log("Generation completed and verified.")
        except Exception as e:
            job.status = "failed"
            job.error = str(e)
            job.stage_message = f"Generation failed: {str(e)}"
            job.add_log(f"ERROR: {str(e)}")

    def get_job(self, job_id: str) -> Optional[GenerationJob]:
        with self._lock:
            return self._jobs.get(job_id)

    def get_job_by_project_id(self, project_id: str) -> Optional[GenerationJob]:
        with self._lock:
            for job in self._jobs.values():
                if job.project_id == project_id:
                    return job
        return None

    def retry_generation(self, job_id: str) -> GenerationJob:
        old_job = self.get_job(job_id)
        if not old_job:
            raise ValueError(f"Generation job '{job_id}' not found.")
        return self.start_generation(old_job.project_id)

    def validate_project(self, project_name: str) -> Dict[str, Any]:
        """Validate actual generated files on disk for a project."""
        slug = sanitize_project_name(project_name)
        if not file_manager.project_exists(slug):
            return {
                "is_valid": False,
                "errors": [f"Generated project '{slug}' not found on disk."],
                "warnings": [],
                "stats": {
                    "total_files": 0,
                    "total_lines_of_code": 0,
                    "python_files": 0,
                    "frontend_files": 0,
                },
            }

        files: Dict[str, str] = {}
        for item in file_manager.list_project_files(slug):
            rel_path = item["path"]
            content = file_manager.read_file(slug, rel_path)
            if content is not None:
                files[rel_path] = content

        val = code_validator.validate_generated_files(files)
        return val.to_dict()


generation_service = GenerationService()

