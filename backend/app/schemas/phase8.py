"""
Phase 8 Pydantic/dataclass schemas for Error Detection, Auto-Fix, and Log Management.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------


class ErrorSeverity(str, Enum):
    CRITICAL = "critical"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ErrorCategory(str, Enum):
    PYTHON_SYNTAX = "python_syntax"
    MISSING_PYTHON_DEP = "missing_python_dep"
    IMPORT_ERROR = "import_error"
    REACT_SYNTAX = "react_syntax"
    JSX_ERROR = "jsx_error"
    NPM_DEPENDENCY = "npm_dependency"
    PORT_CONFLICT = "port_conflict"
    STARTUP_FAILURE = "startup_failure"
    HEALTH_CHECK = "health_check"
    CONFIG = "config"
    MISSING_FILE = "missing_file"


class FixStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    APPLIED = "applied"
    FAILED = "failed"
    SKIPPED = "skipped"
    MANUAL_REQUIRED = "manual_required"


class AppStatusLabel(str, Enum):
    STARTING = "starting"
    INSTALLING_DEPS = "installing_deps"
    VALIDATING = "validating"
    RUNNING = "running"
    FAILED = "failed"
    STOPPED = "stopped"
    RESTARTING = "restarting"


# ---------------------------------------------------------------------------
# Error Report
# ---------------------------------------------------------------------------


class ErrorReport(BaseModel):
    error_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    project_name: str
    category: ErrorCategory
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    message: str
    severity: ErrorSeverity
    suggested_solution: Optional[str] = None
    fix_status: FixStatus = FixStatus.PENDING
    detected_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_id": self.error_id,
            "project_name": self.project_name,
            "category": self.category.value,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "message": self.message,
            "severity": self.severity.value,
            "suggested_solution": self.suggested_solution,
            "fix_status": self.fix_status.value,
            "detected_at": self.detected_at,
        }


# ---------------------------------------------------------------------------
# Patch Proposal (from AI or deterministic)
# ---------------------------------------------------------------------------


class PatchProposal(BaseModel):
    patch_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:8])
    error_id: str
    explanation: str
    file_to_modify: str
    proposed_changes: str  # full replacement content or diff-style description
    reason: str
    potential_impact: str
    requires_approval: bool = True
    proposed_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "patch_id": self.patch_id,
            "error_id": self.error_id,
            "explanation": self.explanation,
            "file_to_modify": self.file_to_modify,
            "proposed_changes": self.proposed_changes,
            "reason": self.reason,
            "potential_impact": self.potential_impact,
            "requires_approval": self.requires_approval,
            "proposed_at": self.proposed_at,
        }


# ---------------------------------------------------------------------------
# Repair Attempt & History
# ---------------------------------------------------------------------------


class RepairAttempt(BaseModel):
    attempt_number: int
    strategy: str  # e.g. "install_python_deps", "ai_patch", "config_fix"
    backup_path: Optional[str] = None
    applied_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    result: str  # "success" | "failed" | "skipped"
    error_after: Optional[str] = None  # re-validated error message after fix

    def to_dict(self) -> Dict[str, Any]:
        return {
            "attempt_number": self.attempt_number,
            "strategy": self.strategy,
            "backup_path": self.backup_path,
            "applied_at": self.applied_at,
            "result": self.result,
            "error_after": self.error_after,
        }


class RepairHistory(BaseModel):
    project_name: str
    repairs: List[Dict[str, Any]] = Field(default_factory=list)
    last_updated: str = Field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "repairs": self.repairs,
            "last_updated": self.last_updated,
        }


# ---------------------------------------------------------------------------
# Dependency Status
# ---------------------------------------------------------------------------


class DependencyStatus(BaseModel):
    project_name: str
    python_ok: bool = False
    node_ok: bool = False
    missing_python: List[str] = Field(default_factory=list)
    missing_node: List[str] = Field(default_factory=list)
    install_log: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "python_ok": self.python_ok,
            "node_ok": self.node_ok,
            "missing_python": self.missing_python,
            "missing_node": self.missing_node,
            "install_log": self.install_log,
        }


# ---------------------------------------------------------------------------
# Detailed App Status (Phase 8 enhanced status)
# ---------------------------------------------------------------------------


class DetailedAppStatus(BaseModel):
    project_name: str
    status_label: AppStatusLabel = AppStatusLabel.STOPPED
    running: bool = False
    healthy: bool = False
    backend_port: Optional[int] = None
    frontend_port: Optional[int] = None
    backend_pid: Optional[int] = None
    frontend_pid: Optional[int] = None
    backend_url: Optional[str] = None
    frontend_url: Optional[str] = None
    errors_count: int = 0
    last_validated: Optional[str] = None
    last_repair: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "project_name": self.project_name,
            "status_label": self.status_label.value,
            "running": self.running,
            "healthy": self.healthy,
            "backend_port": self.backend_port,
            "frontend_port": self.frontend_port,
            "backend_pid": self.backend_pid,
            "frontend_pid": self.frontend_pid,
            "backend_url": self.backend_url,
            "frontend_url": self.frontend_url,
            "errors_count": self.errors_count,
            "last_validated": self.last_validated,
            "last_repair": self.last_repair,
        }

