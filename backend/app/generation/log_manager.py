"""
Log Management and Error Reporting Module for BizForge AI (Phase 8).
Maintains backend, frontend, dependency installation, validation, and runtime logs
along with repair history. Sanitizes sensitive data before exposing via APIs.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.generation.file_manager import file_manager, sanitize_project_name
from app.schemas.phase8 import RepairHistory


# Patterns for sanitizing sensitive credentials from logs
SENSITIVE_PATTERNS = [
    re.compile(r"(password\s*[:=]\s*)(['\"][^'\"]*['\"]|\S+)", re.IGNORECASE),
    re.compile(r"(token\s*[:=]\s*)(['\"][^'\"]*['\"]|\S+)", re.IGNORECASE),
    re.compile(r"(api[_-]?key\s*[:=]\s*)(['\"][^'\"]*['\"]|\S+)", re.IGNORECASE),
    re.compile(r"(secret\s*[:=]\s*)(['\"][^'\"]*['\"]|\S+)", re.IGNORECASE),
    re.compile(r"(authorization\s*:\s*Bearer\s+)(\S+)", re.IGNORECASE),
]


def sanitize_log_text(text: str) -> str:
    """Mask credentials, passwords, tokens, and API keys in log text."""
    if not text:
        return ""
    sanitized = text
    for pattern in SENSITIVE_PATTERNS:
        sanitized = pattern.sub(r"\1***REDACTED***", sanitized)
    return sanitized


class LogManager:
    """Manages logs, validation records, and repair history for generated projects."""

    def __init__(self, projects_dir: Optional[Path] = None):
        self.projects_dir = projects_dir or Path("generated_projects").resolve()

    def _get_project_dir(self, project_name: str) -> Path:
        slug = sanitize_project_name(project_name)
        return (self.projects_dir / slug).resolve()

    def get_log_file_path(self, project_name: str, log_type: str) -> Path:
        """Return the path for a given log type."""
        p_dir = self._get_project_dir(project_name)
        log_type = log_type.lower()
        if log_type == "backend":
            return p_dir / "backend" / "app_run.log"
        elif log_type == "frontend":
            fe_log = p_dir / "frontend" / "frontend_run.log"
            if not fe_log.exists():
                alt = p_dir / "frontend" / "frontend.log"
                if alt.exists():
                    return alt
            return fe_log
        elif log_type in ("dep", "deps", "dependency", "dependencies"):
            return p_dir / ".dep_install.log"
        elif log_type == "validation":
            return p_dir / ".validation.log"
        elif log_type == "runtime":
            return p_dir / ".runtime_error.log"
        else:
            return p_dir / f".{log_type}.log"

    def read_log(self, project_name: str, log_type: str, max_lines: int = 500) -> str:
        """Read and sanitize content of a project log file."""
        log_path = self.get_log_file_path(project_name, log_type)
        if not log_path.exists():
            return f"No {log_type} log found for project '{project_name}'."
        try:
            with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
                trimmed = lines[-max_lines:] if len(lines) > max_lines else lines
                return sanitize_log_text("".join(trimmed))
        except Exception as e:
            return f"Error reading {log_type} log: {str(e)}"

    def append_log(self, project_name: str, log_type: str, message: str) -> None:
        """Append a timestamped message to a project log file."""
        log_path = self.get_log_file_path(project_name, log_type)
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{timestamp}] {message.strip()}\n")
        except Exception:
            pass

    def write_validation_log(self, project_name: str, validation_data: Dict[str, Any]) -> None:
        """Write validation results to .validation.log and .validation.json."""
        p_dir = self._get_project_dir(project_name)
        try:
            p_dir.mkdir(parents=True, exist_ok=True)
            # Write JSON
            json_path = p_dir / ".validation.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(validation_data, f, indent=2)

            # Append text log
            log_path = p_dir / ".validation.log"
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
            errors_cnt = len(validation_data.get("errors", []))
            is_valid = validation_data.get("is_valid", False)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{timestamp}] Validation: is_valid={is_valid}, errors={errors_cnt}\n")
                for err in validation_data.get("errors", []):
                    msg = err if isinstance(err, str) else err.get("message", str(err))
                    f.write(f"  - {msg}\n")
        except Exception:
            pass

    def get_repair_history(self, project_name: str) -> RepairHistory:
        """Retrieve repair history for a project."""
        p_dir = self._get_project_dir(project_name)
        history_path = p_dir / ".repair_history.json"
        if not history_path.exists():
            return RepairHistory(project_name=sanitize_project_name(project_name), repairs=[])
        try:
            with open(history_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return RepairHistory(**data)
        except Exception:
            return RepairHistory(project_name=sanitize_project_name(project_name), repairs=[])

    def record_repair_attempt(self, project_name: str, repair_data: Dict[str, Any]) -> None:
        """Record a repair attempt in the project's repair history."""
        p_dir = self._get_project_dir(project_name)
        p_dir.mkdir(parents=True, exist_ok=True)
        history = self.get_repair_history(project_name)
        history.repairs.append(repair_data)
        history.last_updated = datetime.utcnow().isoformat()

        history_path = p_dir / ".repair_history.json"
        try:
            with open(history_path, "w", encoding="utf-8") as f:
                json.dump(history.to_dict(), f, indent=2)
        except Exception:
            pass

        # Also write to runtime error log for traceability
        attempt_num = repair_data.get("attempt_number", 1)
        strategy = repair_data.get("strategy", "unknown")
        res = repair_data.get("result", "unknown")
        self.append_log(
            project_name,
            "runtime",
            f"AutoFix Attempt #{attempt_num} [{strategy}]: result={res}"
        )


log_manager = LogManager()

