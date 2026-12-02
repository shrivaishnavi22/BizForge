"""
Safe Automatic Error Fixing Engine for BizForge AI (Phase 8).
Executes deterministic repairs (dependency installation, configuration fixes)
and generates AI-assisted patch proposals via local Ollama with safety controls,
backup creation, path traversal defense, and user approval workflows.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.generation.dependency_manager import dependency_manager
from app.generation.error_detector import error_detector
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.log_manager import log_manager
from app.schemas.phase8 import (
    ErrorCategory,
    ErrorReport,
    ErrorSeverity,
    FixStatus,
    PatchProposal,
    RepairAttempt,
    RepairHistory,
)
from app.services.ollama_service import ollama_service


FORBIDDEN_FILES = {".env", ".env.local", ".env.production", ".env.development", "id_rsa", "credentials.json"}
MAX_REPAIR_ATTEMPTS = 3


class PathTraversalError(Exception):
    """Raised when an operation attempts to escape the project directory."""
    pass


class ForbiddenFileError(Exception):
    """Raised when an operation targets sensitive configuration or secret files."""
    pass


class AutoFixer:
    """Safely fixes generated software issues with deterministic fixes and AI proposals."""

    def __init__(self, projects_dir: Optional[Path] = None):
        self.projects_dir = projects_dir or Path("generated_projects").resolve()

    def resolve_project_dir(self, project_name_or_dir: Any) -> Path:
        """Resolve a Path or project name to an absolute Path."""
        if isinstance(project_name_or_dir, Path):
            return project_name_or_dir.resolve()
        if isinstance(project_name_or_dir, str):
            p = Path(project_name_or_dir)
            if p.exists() and p.is_dir():
                return p.resolve()
            slug = sanitize_project_name(project_name_or_dir)
            return file_manager.get_project_dir(slug).resolve()
        raise ValueError(f"Invalid project identifier: {project_name_or_dir}")

    # -----------------------------------------------------------------------
    # Safety Checks & Backups
    # -----------------------------------------------------------------------

    def validate_safe_target_path(self, project_dir: Path, target_path_rel: str) -> Path:
        """
        Verify that target path is within project_dir and not a forbidden secret file.
        Raises PathTraversalError or ForbiddenFileError if unsafe.
        """
        project_dir = project_dir.resolve()
        # Clean relative path string
        clean_rel = target_path_rel.replace("\\", "/").lstrip("/")

        target = (project_dir / clean_rel).resolve()

        # Path traversal check
        try:
            target.relative_to(project_dir)
        except ValueError:
            raise PathTraversalError(f"Security Block: Path traversal detected. '{target_path_rel}' escapes '{project_dir}'.")

        # Secret / Credential file check
        if target.name.lower() in FORBIDDEN_FILES or target.name.startswith(".env"):
            raise ForbiddenFileError(f"Security Block: Modifying sensitive file '{target.name}' is prohibited.")

        return target

    def create_backup(self, project_dir: Path, target_file: Path) -> Path:
        """Create a timestamped backup copy in .backups directory."""
        backups_dir = project_dir / ".backups"
        backups_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        rel_name = target_file.name
        backup_file = backups_dir / f"{timestamp}_{rel_name}"

        shutil.copy2(target_file, backup_file)
        return backup_file

    # -----------------------------------------------------------------------
    # Deterministic Fixes
    # -----------------------------------------------------------------------

    def apply_deterministic_fix(self, project_dir: Path, error: ErrorReport) -> Dict[str, Any]:
        """Apply deterministic, safe fixes for known error categories."""
        slug = project_dir.name

        if error.category == ErrorCategory.MISSING_PYTHON_DEP:
            # Install declared dependency
            res = dependency_manager.install_python_deps(project_dir)
            success = res.get("success", False)
            return {
                "success": success,
                "strategy": "install_python_deps",
                "message": res.get("message") or res.get("error"),
                "error_id": error.error_id,
            }

        elif error.category == ErrorCategory.NPM_DEPENDENCY:
            # Install declared npm dependencies
            res = dependency_manager.install_node_deps(project_dir)
            success = res.get("success", False)
            return {
                "success": success,
                "strategy": "install_node_deps",
                "message": res.get("message") or res.get("error"),
                "error_id": error.error_id,
            }

        return {
            "success": False,
            "strategy": "none",
            "message": f"No deterministic fix available for category: {error.category.value}",
            "error_id": error.error_id,
        }

    # -----------------------------------------------------------------------
    # AI-Assisted Patch Proposals (Ollama)
    # -----------------------------------------------------------------------

    def generate_ai_patch_proposal(self, project_dir: Path, error: ErrorReport) -> Optional[PatchProposal]:
        """
        Request a structured, minimal patch from local Ollama model.
        Returns a PatchProposal requiring human approval.
        """
        if not error.file_path:
            return None

        try:
            target_file = self.validate_safe_target_path(project_dir, error.file_path)
        except (PathTraversalError, ForbiddenFileError):
            return None

        if not target_file.exists():
            return None

        try:
            content = target_file.read_text(encoding="utf-8")
        except Exception:
            return None

        # Build prompt requesting strict JSON patch
        prompt = (
            f"You are BizForge AI's autonomous software repair engine. "
            f"Fix the following error in this source file.\n\n"
            f"File: {error.file_path}\n"
            f"Line: {error.line_number}\n"
            f"Error: {error.message}\n\n"
            f"Source code:\n```\n{content}\n```\n\n"
            f"Return ONLY a valid JSON object with EXACTLY these keys:\n"
            f'{{\n  "explanation": "Brief explanation of the bug",\n  "file_to_modify": "{error.file_path}",\n  "proposed_changes": "Complete corrected file content",\n  "reason": "Why this fixes the issue",\n  "potential_impact": "Potential side-effects or None"\n}}\n'
            f"Do not include any prose before or after the JSON."
        )

        try:
            resp = ollama_service.generate_text(prompt, model=None, timeout=60.0)
            if not resp or not resp.get("response"):
                return None

            raw_text = resp["response"].strip()
            # Extract JSON block if wrapped in markdown
            if "```json" in raw_text:
                raw_text = raw_text.split("```json")[1].split("```")[0].strip()
            elif "```" in raw_text:
                raw_text = raw_text.split("```")[1].split("```")[0].strip()

            data = json.loads(raw_text)
            return PatchProposal(
                error_id=error.error_id,
                explanation=data.get("explanation", "AI proposed fix"),
                file_to_modify=error.file_path,
                proposed_changes=data.get("proposed_changes", ""),
                reason=data.get("reason", "Resolves syntax/logic error"),
                potential_impact=data.get("potential_impact", "Minimal"),
                requires_approval=True,
            )
        except Exception:
            return None

    # -----------------------------------------------------------------------
    # Patch Application (With Safety & Approval)
    # -----------------------------------------------------------------------

    def apply_patch(self, project_name_or_dir: Any, proposal: PatchProposal) -> Dict[str, Any]:
        """
        Apply an approved patch proposal:
        1. Validates path against directory traversal
        2. Blocks forbidden .env / secret modification
        3. Creates safety backup in .backups/
        4. Writes modifications
        5. Reruns validation
        6. Logs repair attempt into history
        """
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name

        # 1 & 2. Path Safety Checks
        try:
            target_file = self.validate_safe_target_path(p_dir, proposal.file_to_modify)
        except (PathTraversalError, ForbiddenFileError) as exc:
            return {
                "success": False,
                "error": str(exc),
                "patch_id": proposal.patch_id,
            }

        # Check existing repair attempts to prevent infinite loop
        history = log_manager.get_repair_history(slug)
        attempts_for_error = [
            r for r in history.repairs
            if r.get("error_id") == proposal.error_id or r.get("target_file") == proposal.file_to_modify
        ]
        if len(attempts_for_error) >= MAX_REPAIR_ATTEMPTS:
            err_msg = f"Maximum auto-repair attempts ({MAX_REPAIR_ATTEMPTS}) reached for {proposal.file_to_modify}. Manual intervention required."
            log_manager.append_log(slug, "runtime", err_msg)
            return {
                "success": False,
                "error": err_msg,
                "patch_id": proposal.patch_id,
                "manual_required": True,
                "attempts_used": len(attempts_for_error),
            }

        # 3. Create Backup
        backup_path = None
        if target_file.exists():
            backup_path = self.create_backup(p_dir, target_file)

        # 4. Write proposed modifications
        try:
            target_file.parent.mkdir(parents=True, exist_ok=True)
            target_file.write_text(proposal.proposed_changes, encoding="utf-8")
        except Exception as exc:
            return {
                "success": False,
                "error": f"Failed to write patch: {str(exc)}",
                "patch_id": proposal.patch_id,
            }

        # 5. Revalidate
        val_result = error_detector.run_full_validation(p_dir)

        # Check if the patched file specifically is now syntactically clean
        is_file_clean = True
        if target_file.suffix == ".py":
            try:
                compile(target_file.read_text(encoding="utf-8"), str(target_file), "exec")
            except Exception:
                is_file_clean = False

        # Fixed if file compiles cleanly and no errors remain for this specific file
        file_has_remaining_errors = any(
            proposal.file_to_modify in (e.get("file_path") or "")
            for e in val_result.get("errors", [])
            if e.get("severity") in ("critical", "error")
        )
        is_fixed = is_file_clean and not file_has_remaining_errors

        attempt_record = {
            "attempt_number": len(attempts_for_error) + 1,
            "strategy": "ai_patch",
            "error_id": proposal.error_id,
            "target_file": proposal.file_to_modify,
            "backup_path": str(backup_path.relative_to(p_dir)).replace("\\", "/") if backup_path else None,
            "applied_at": datetime.utcnow().isoformat(),
            "result": "success" if is_fixed else "partial_or_remaining_issues",
            "error_after": None if is_fixed else f"{val_result.get('critical_errors', 0)} critical errors remain",
        }

        # 6. Record repair history
        log_manager.record_repair_attempt(slug, attempt_record)

        return {
            "success": is_fixed,
            "patch_id": proposal.patch_id,
            "backup_file": str(backup_path) if backup_path else None,
            "revalidation": val_result,
            "message": "Patch successfully applied and verified." if is_fixed else "Patch applied, but issues remain. Check validation logs.",
        }

    # -----------------------------------------------------------------------
    # Full Auto-Fix Orchestrator
    # -----------------------------------------------------------------------

    def run_auto_fix_pipeline(
        self,
        project_name_or_dir: Any,
        require_approval: bool = True,
    ) -> Dict[str, Any]:
        """
        Orchestrate the complete auto-fix pipeline:
        Validation -> Error Detection -> Classification -> Deterministic Fixes -> AI Patch Proposals
        """
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name

        # Initial validation
        val_result = error_detector.run_full_validation(p_dir)
        raw_errors = val_result.get("errors", [])

        if not raw_errors or val_result.get("is_valid", False):
            return {
                "project_name": slug,
                "status": "clean",
                "message": "No errors detected in project.",
                "repaired": [],
                "proposals": [],
            }

        repaired_items = []
        pending_proposals = []

        for err_dict in raw_errors:
            err = ErrorReport(**err_dict)

            # Try deterministic fix first
            if err.category in (ErrorCategory.MISSING_PYTHON_DEP, ErrorCategory.NPM_DEPENDENCY):
                det_res = self.apply_deterministic_fix(p_dir, err)
                if det_res.get("success"):
                    repaired_items.append({
                        "error_id": err.error_id,
                        "category": err.category.value,
                        "fix": det_res,
                        "status": "fixed",
                    })
                    # Record attempt
                    log_manager.record_repair_attempt(slug, {
                        "attempt_number": 1,
                        "strategy": det_res.get("strategy"),
                        "error_id": err.error_id,
                        "result": "success",
                        "applied_at": datetime.utcnow().isoformat(),
                    })
                    continue

            # If syntax error or code issue, propose AI patch
            if err.category in (
                ErrorCategory.PYTHON_SYNTAX,
                ErrorCategory.JSX_ERROR,
                ErrorCategory.REACT_SYNTAX,
                ErrorCategory.IMPORT_ERROR,
            ):
                proposal = self.generate_ai_patch_proposal(p_dir, err)
                if proposal:
                    if not require_approval:
                        # Auto-apply if explicit flag is passed (e.g. In batch testing)
                        apply_res = self.apply_patch(p_dir, proposal)
                        repaired_items.append({
                            "error_id": err.error_id,
                            "category": err.category.value,
                            "fix": apply_res,
                            "status": "applied" if apply_res.get("success") else "failed",
                        })
                    else:
                        pending_proposals.append(proposal.to_dict())

        # Re-check after repairs
        post_val = error_detector.run_full_validation(p_dir)

        return {
            "project_name": slug,
            "status": "success" if post_val.get("is_valid") else "needs_attention",
            "repaired_count": len(repaired_items),
            "repaired": repaired_items,
            "pending_proposals_count": len(pending_proposals),
            "proposals": pending_proposals,
            "final_validation": post_val,
        }

    def attempt_bounded_repairs(
        self,
        project_name_or_dir: Any,
        max_attempts: int = MAX_REPAIR_ATTEMPTS,
        allow_ai: bool = False,
        include_deps: bool = True,
    ) -> Dict[str, Any]:
        """
        Run bounded repair-and-revalidate cycles (up to `max_attempts`).
        - Always attempts deterministic repairs (e.g. missing dependencies).
        - Only invokes AI patch generation when `allow_ai=True`.
        - Revalidates after every repair cycle and stops as soon as valid or limit reached.
        """
        p_dir = self.resolve_project_dir(project_name_or_dir)
        attempts_performed = 0
        all_repairs: List[Dict[str, Any]] = []
        val_result = error_detector.run_full_validation(p_dir, include_deps=include_deps)

        while not val_result.get("is_valid", False) and attempts_performed < max_attempts:
            attempts_performed += 1
            made_progress = False
            critical_errors = [
                ErrorReport(**e)
                for e in val_result.get("errors", [])
                if e.get("severity") in ("critical", "error")
            ]

            for err in critical_errors:
                if err.category in (ErrorCategory.MISSING_PYTHON_DEP, ErrorCategory.NPM_DEPENDENCY):
                    det_res = self.apply_deterministic_fix(p_dir, err)
                    all_repairs.append({
                        "attempt": attempts_performed,
                        "error_id": err.error_id,
                        "strategy": det_res.get("strategy"),
                        "success": det_res.get("success", False),
                        "message": det_res.get("message"),
                    })
                    if det_res.get("success"):
                        made_progress = True
                elif allow_ai and err.category in (
                    ErrorCategory.PYTHON_SYNTAX,
                    ErrorCategory.JSX_ERROR,
                    ErrorCategory.REACT_SYNTAX,
                    ErrorCategory.IMPORT_ERROR,
                ):
                    proposal = self.generate_ai_patch_proposal(p_dir, err)
                    if proposal:
                        apply_res = self.apply_patch(p_dir, proposal)
                        all_repairs.append({
                            "attempt": attempts_performed,
                            "error_id": err.error_id,
                            "strategy": "ai_patch",
                            "success": apply_res.get("success", False),
                            "message": apply_res.get("message") or apply_res.get("error"),
                        })
                        if apply_res.get("success"):
                            made_progress = True

            val_result = error_detector.run_full_validation(p_dir, include_deps=include_deps)
            if not made_progress:
                break

        return {
            "is_valid": val_result.get("is_valid", False),
            "attempts_performed": attempts_performed,
            "max_attempts": max_attempts,
            "repairs": all_repairs,
            "validation": val_result,
        }


auto_fixer = AutoFixer()
