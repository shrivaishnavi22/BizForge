"""
Autonomous Error Detection Engine for BizForge AI (Phase 8).
Detects Python syntax errors, missing dependencies, import errors,
React/JSX compilation issues, missing npm packages, configuration issues,
port conflicts, and application startup failures.
"""
from __future__ import annotations

import ast
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.generation.dependency_manager import dependency_manager
from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.log_manager import log_manager
from app.generation.validation import (
    PLACEHOLDER_PATTERN,
    RELATIVE_IMPORT_PATTERN,
    _resolve_relative_import,
    code_validator,
    run_jsx_ast_checker,
)
from app.schemas.phase8 import ErrorCategory, ErrorReport, ErrorSeverity, FixStatus


class ErrorDetector:
    """Detects static and runtime errors in generated applications."""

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
    # Python Backend Analysis
    # -----------------------------------------------------------------------

    def detect_python_syntax_errors(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Compile each .py file to detect syntax errors with line/column numbers."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        reports: List[ErrorReport] = []

        be_dir = p_dir / "backend"
        target_dir = be_dir if be_dir.exists() else p_dir

        for py_file in target_dir.rglob("*.py"):
            # Skip virtual environments or hidden dirs if any
            if "venv" in py_file.parts or ".pytest_cache" in py_file.parts:
                continue
            try:
                content = py_file.read_text(encoding="utf-8")
                compile(content, str(py_file), "exec")
            except SyntaxError as exc:
                rel_path = str(py_file.relative_to(p_dir)).replace("\\", "/")
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.PYTHON_SYNTAX,
                        file_path=rel_path,
                        line_number=exc.lineno,
                        message=f"Python Syntax Error: {exc.msg} at line {exc.lineno}, col {exc.offset}",
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution="Fix syntax at the specified line or use Auto-Fix to patch.",
                        fix_status=FixStatus.PENDING,
                    )
                )
            except Exception as exc:
                rel_path = str(py_file.relative_to(p_dir)).replace("\\", "/")
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.PYTHON_SYNTAX,
                        file_path=rel_path,
                        line_number=None,
                        message=f"Failed to compile Python file: {str(exc)}",
                        severity=ErrorSeverity.ERROR,
                        suggested_solution="Inspect file encoding and syntax.",
                        fix_status=FixStatus.PENDING,
                    )
                )

        return reports

    def detect_missing_python_deps(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Detect declared Python packages that are missing from the current environment."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        reports: List[ErrorReport] = []

        missing = dependency_manager.check_missing_python_deps(p_dir)
        for pkg in missing:
            reports.append(
                ErrorReport(
                    project_name=slug,
                    category=ErrorCategory.MISSING_PYTHON_DEP,
                    file_path="backend/requirements.txt",
                    line_number=None,
                    message=f"Missing required Python dependency: '{pkg}'",
                    severity=ErrorSeverity.CRITICAL,
                    suggested_solution=f"Install missing package via pip or run Auto-Fix.",
                    fix_status=FixStatus.PENDING,
                )
            )

        return reports

    def detect_missing_config_files(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Check for essential backend and frontend configuration files."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        reports: List[ErrorReport] = []

        required_be = [
            ("backend/app/main.py", ErrorSeverity.CRITICAL, "FastAPI main application entry point"),
            ("backend/requirements.txt", ErrorSeverity.ERROR, "Backend requirements manifest"),
        ]

        for rel, sev, desc in required_be:
            target = p_dir / rel
            if not target.exists():
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.MISSING_FILE,
                        file_path=rel,
                        line_number=None,
                        message=f"Missing required file '{rel}' ({desc}).",
                        severity=sev,
                        suggested_solution=f"Regenerate project or restore {rel}.",
                        fix_status=FixStatus.PENDING,
                    )
                )

        # Check frontend package.json if frontend dir exists
        fe_dir = p_dir / "frontend"
        if fe_dir.exists():
            pkg_json = fe_dir / "package.json"
            if not pkg_json.exists():
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.MISSING_FILE,
                        file_path="frontend/package.json",
                        line_number=None,
                        message="Missing 'frontend/package.json' for React application.",
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution="Restore package.json for frontend build.",
                        fix_status=FixStatus.PENDING,
                    )
                )

        return reports

    # -----------------------------------------------------------------------
    # React Frontend Analysis
    # -----------------------------------------------------------------------

    def detect_missing_node_deps(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Detect missing npm packages."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        reports: List[ErrorReport] = []

        fe_dir = p_dir / "frontend"
        if not fe_dir.exists() or not (fe_dir / "package.json").exists():
            return []

        missing = dependency_manager.check_missing_node_deps(p_dir)
        if missing:
            reports.append(
                ErrorReport(
                    project_name=slug,
                    category=ErrorCategory.NPM_DEPENDENCY,
                    file_path="frontend/package.json",
                    line_number=None,
                    message=f"Missing node dependencies: {', '.join(missing[:5])}" + (f" and {len(missing)-5} more" if len(missing) > 5 else ""),
                    severity=ErrorSeverity.CRITICAL,
                    suggested_solution="Run 'npm install' or trigger Auto-Fix to install packages.",
                    fix_status=FixStatus.PENDING,
                )
            )

        return reports

    def detect_backend_import_errors(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Detect missing local `app.*` Python module imports in backend/app/."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        reports: List[ErrorReport] = []

        be_app_dir = p_dir / "backend" / "app"
        if not be_app_dir.exists():
            return reports

        all_paths = {
            str(f.relative_to(p_dir)).replace("\\", "/")
            for f in (p_dir / "backend").rglob("*.py")
            if "venv" not in f.parts and ".pytest_cache" not in f.parts
        }

        for py_file in be_app_dir.rglob("*.py"):
            if "venv" in py_file.parts or ".pytest_cache" in py_file.parts:
                continue
            try:
                content = py_file.read_text(encoding="utf-8")
            except Exception:
                continue
            rel_path = str(py_file.relative_to(p_dir)).replace("\\", "/")
            for issue in code_validator.validate_python_local_imports(content, rel_path, all_paths):
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.IMPORT_ERROR,
                        file_path=issue["file_path"],
                        line_number=issue["line_number"],
                        message=issue["message"],
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution="Create the missing module or fix the import path.",
                        fix_status=FixStatus.PENDING,
                    )
                )
        return reports

    def detect_react_syntax_errors(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Inspect JS/JSX/TS/TSX files for syntax, unresolved placeholders, undefined JSX vars, and missing imports."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        reports: List[ErrorReport] = []

        fe_dir = p_dir / "frontend" / "src"
        if not fe_dir.exists():
            fe_dir = p_dir / "src"
            if not fe_dir.exists():
                return []

        all_fe_paths = {
            str(f.relative_to(p_dir)).replace("\\", "/")
            for f in p_dir.rglob("*")
            if f.is_file() and "node_modules" not in f.parts
        }
        js_files_for_ast: List[Dict[str, str]] = []

        for f_path in fe_dir.rglob("*"):
            if not f_path.is_file() or f_path.suffix not in (".js", ".jsx", ".ts", ".tsx"):
                continue

            try:
                content = f_path.read_text(encoding="utf-8")
            except Exception:
                continue

            rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
            js_files_for_ast.append({"path": rel, "content": content})

            # Unresolved template placeholder check
            for m in PLACEHOLDER_PATTERN.finditer(content):
                line_no = content[: m.start()].count("\n") + 1
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.JSX_ERROR,
                        file_path=rel,
                        line_number=line_no,
                        message=f"Unresolved template placeholder '{m.group(0)}' at line {line_no}",
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution="Substitute the template placeholder or define the variable.",
                        fix_status=FixStatus.PENDING,
                    )
                )

            # Relative import check
            for m in RELATIVE_IMPORT_PATTERN.finditer(content):
                imp_spec = m.group(1)
                line_no = content[: m.start()].count("\n") + 1
                candidates = _resolve_relative_import(rel, imp_spec)
                if not any(c in all_fe_paths for c in candidates):
                    reports.append(
                        ErrorReport(
                            project_name=slug,
                            category=ErrorCategory.IMPORT_ERROR,
                            file_path=rel,
                            line_number=line_no,
                            message=f"Missing relative import '{imp_spec}' at line {line_no}",
                            severity=ErrorSeverity.CRITICAL,
                            suggested_solution=f"Ensure '{imp_spec}' exists or fix the import path.",
                            fix_status=FixStatus.PENDING,
                        )
                    )

        ast_issues = run_jsx_ast_checker(js_files_for_ast)
        if ast_issues is not None:
            for item in ast_issues:
                file_rel = item.get("file", "")
                kind = item.get("kind", "syntax")
                cat = (
                    ErrorCategory.JSX_ERROR
                    if file_rel.endswith((".jsx", ".tsx")) or kind.startswith("undefined_jsx")
                    else ErrorCategory.REACT_SYNTAX
                )
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=cat,
                        file_path=file_rel,
                        line_number=item.get("line"),
                        message=f"{item.get('message')} (line {item.get('line')})",
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution=f"Fix {kind.replace('_', ' ')} in {file_rel}.",
                        fix_status=FixStatus.PENDING,
                    )
                )
            return reports

        # Fallback bracket/tag balance if Node/@babel/parser is unavailable
        for item in js_files_for_ast:
            content = item["content"]
            rel = item["path"]
            f_path = p_dir / rel

            # Bracket balancing
            stack = []
            pairs = {")": "(", "}": "{", "]": "["}
            in_single = False
            in_double = False
            in_template = False
            escape = False
            line_no = 1
            error_found = False

            for idx, ch in enumerate(content):
                if ch == "\n":
                    line_no += 1
                if escape:
                    escape = False
                    continue
                if ch == "\\":
                    escape = True
                    continue

                if ch == "'" and not in_double and not in_template:
                    in_single = not in_single
                    continue
                if ch == '"' and not in_single and not in_template:
                    in_double = not in_double
                    continue
                if ch == "`" and not in_single and not in_double:
                    in_template = not in_template
                    continue
                if in_single or in_double or in_template:
                    continue

                if ch in "({[":
                    stack.append((ch, line_no))
                elif ch in ")}]":
                    if not stack:
                        rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
                        reports.append(
                            ErrorReport(
                                project_name=slug,
                                category=ErrorCategory.JSX_ERROR,
                                file_path=rel,
                                line_number=line_no,
                                message=f"Unmatched closing bracket '{ch}' at line {line_no}",
                                severity=ErrorSeverity.CRITICAL,
                                suggested_solution=f"Check bracket balance in {f_path.name}",
                                fix_status=FixStatus.PENDING,
                            )
                        )
                        error_found = True
                        break
                    open_ch, open_line = stack.pop()
                    if open_ch != pairs[ch]:
                        rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
                        reports.append(
                            ErrorReport(
                                project_name=slug,
                                category=ErrorCategory.JSX_ERROR,
                                file_path=rel,
                                line_number=line_no,
                                message=f"Mismatched bracket: expected partner for '{open_ch}' (line {open_line}), found '{ch}' at line {line_no}",
                                severity=ErrorSeverity.CRITICAL,
                                suggested_solution=f"Fix mismatched bracket in {f_path.name}",
                                fix_status=FixStatus.PENDING,
                            )
                        )
                        error_found = True
                        break

            if not error_found and stack:
                open_ch, open_line = stack[-1]
                rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
                reports.append(
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.JSX_ERROR,
                        file_path=rel,
                        line_number=open_line,
                        message=f"Unclosed '{open_ch}' opened at line {open_line}",
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution=f"Close bracket opened at line {open_line}",
                        fix_status=FixStatus.PENDING,
                    )
                )
                error_found = True

            # 2. JSX Tag Balancing (for .jsx and .tsx files)
            if not error_found and f_path.suffix in (".jsx", ".tsx"):
                cleaned = re.sub(r"/\*.*?\*/", "", content, flags=re.DOTALL)
                cleaned = re.sub(r"//.*", "", cleaned)
                tag_pattern = re.compile(r"<(/)?([a-zA-Z][a-zA-Z0-9]*)(?:\s+[^>/]*)?(/)?>")
                tag_stack = []
                void_tags = {"img", "input", "br", "hr", "meta", "link"}

                for match in tag_pattern.finditer(cleaned):
                    is_closing, tag_name, is_self_closing = match.groups()
                    if tag_name.lower() in void_tags or is_self_closing:
                        continue

                    tag_line = content[:match.start()].count("\n") + 1

                    if is_closing:
                        if not tag_stack:
                            rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
                            reports.append(
                                ErrorReport(
                                    project_name=slug,
                                    category=ErrorCategory.JSX_ERROR,
                                    file_path=rel,
                                    line_number=tag_line,
                                    message=f"Unmatched closing JSX tag '</{tag_name}>' at line {tag_line}",
                                    severity=ErrorSeverity.CRITICAL,
                                    suggested_solution=f"Remove or balance closing tag in {f_path.name}",
                                    fix_status=FixStatus.PENDING,
                                )
                            )
                            break
                        open_tag, open_line = tag_stack.pop()
                        if open_tag != tag_name:
                            rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
                            reports.append(
                                ErrorReport(
                                    project_name=slug,
                                    category=ErrorCategory.JSX_ERROR,
                                    file_path=rel,
                                    line_number=tag_line,
                                    message=f"Mismatched JSX tag: expected '</{open_tag}>' (opened line {open_line}), found '</{tag_name}>' at line {tag_line}",
                                    severity=ErrorSeverity.CRITICAL,
                                    suggested_solution=f"Balance JSX tags in {f_path.name}",
                                    fix_status=FixStatus.PENDING,
                                )
                            )
                            break
                    else:
                        tag_stack.append((tag_name, tag_line))

                if tag_stack and not error_found:
                    open_tag, open_line = tag_stack[-1]
                    rel = str(f_path.relative_to(p_dir)).replace("\\", "/")
                    reports.append(
                        ErrorReport(
                            project_name=slug,
                            category=ErrorCategory.JSX_ERROR,
                            file_path=rel,
                            line_number=open_line,
                            message=f"Unclosed JSX tag '<{open_tag}>' opened at line {open_line}",
                            severity=ErrorSeverity.CRITICAL,
                            suggested_solution=f"Close tag '<{open_tag}>' before end of component",
                            fix_status=FixStatus.PENDING,
                        )
                    )

        return reports

    def detect_vite_build_errors(self, project_name_or_dir: Any) -> List[ErrorReport]:
        """Run a test Vite build in production mode if node_modules exists."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name
        fe_dir = p_dir / "frontend"
        if not fe_dir.exists() or not (fe_dir / "node_modules").exists():
            return []

        npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
        try:
            res = subprocess.run(
                [npm_cmd, "run", "build"],
                cwd=str(fe_dir),
                capture_output=True,
                text=True,
                timeout=60,
            )
            if res.returncode != 0:
                # Parse output for file and line
                err_text = res.stderr or res.stdout
                file_match = re.search(r"src/([^:\s]+):(\d+):(\d+)", err_text)
                file_path = f"frontend/src/{file_match.group(1)}" if file_match else "frontend/src/App.jsx"
                line_no = int(file_match.group(2)) if file_match else None
                first_err_line = err_text.strip().split("\n")[-1] if err_text else "Vite build failed."

                return [
                    ErrorReport(
                        project_name=slug,
                        category=ErrorCategory.REACT_SYNTAX,
                        file_path=file_path,
                        line_number=line_no,
                        message=f"Vite Build Failure: {first_err_line}",
                        severity=ErrorSeverity.CRITICAL,
                        suggested_solution="Resolve React/JSX compilation error.",
                        fix_status=FixStatus.PENDING,
                    )
                ]
        except Exception:
            pass

        return []

    # -----------------------------------------------------------------------
    # Port Conflict & Runtime Analysis
    # -----------------------------------------------------------------------

    @staticmethod
    def detect_port_conflict(port: int) -> bool:
        """Check whether a specific TCP port is already bound on localhost."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return False  # Free
            except OSError:
                return True  # Occupied

    def check_port_conflicts(self, preferred_backend_port: int, preferred_frontend_port: int) -> List[ErrorReport]:
        """Detect whether preferred ports are occupied."""
        reports: List[ErrorReport] = []
        if self.detect_port_conflict(preferred_backend_port):
            reports.append(
                ErrorReport(
                    project_name="general",
                    category=ErrorCategory.PORT_CONFLICT,
                    file_path=None,
                    line_number=None,
                    message=f"Preferred backend port {preferred_backend_port} is already in use.",
                    severity=ErrorSeverity.WARNING,
                    suggested_solution="Launcher will automatically re-allocate to next free port.",
                    fix_status=FixStatus.PENDING,
                )
            )
        if self.detect_port_conflict(preferred_frontend_port):
            reports.append(
                ErrorReport(
                    project_name="general",
                    category=ErrorCategory.PORT_CONFLICT,
                    file_path=None,
                    line_number=None,
                    message=f"Preferred frontend port {preferred_frontend_port} is already in use.",
                    severity=ErrorSeverity.WARNING,
                    suggested_solution="Launcher will automatically re-allocate to next free port.",
                    fix_status=FixStatus.PENDING,
                )
            )
        return reports

    # -----------------------------------------------------------------------
    # Full Pre-flight Project Validation
    # -----------------------------------------------------------------------

    def run_full_validation(self, project_name_or_dir: Any, include_deps: bool = True) -> Dict[str, Any]:
        """Execute full static and (optionally) dependency error detection suite."""
        p_dir = self.resolve_project_dir(project_name_or_dir)
        slug = p_dir.name

        errors: List[ErrorReport] = []

        # 1. Config files
        errors.extend(self.detect_missing_config_files(p_dir))

        # 2. Python syntax & local imports
        errors.extend(self.detect_python_syntax_errors(p_dir))
        errors.extend(self.detect_backend_import_errors(p_dir))

        # 3. Python missing dependencies
        if include_deps:
            errors.extend(self.detect_missing_python_deps(p_dir))

        # 4. React syntax / placeholders / undefined JSX vars / relative imports
        errors.extend(self.detect_react_syntax_errors(p_dir))

        # 5. Missing node dependencies
        if include_deps:
            errors.extend(self.detect_missing_node_deps(p_dir))

        # 6. Vite build verification (if node_modules installed)
        if include_deps:
            errors.extend(self.detect_vite_build_errors(p_dir))

        # Classify errors vs warnings and backend vs frontend
        critical_count = sum(1 for e in errors if e.severity in (ErrorSeverity.CRITICAL, ErrorSeverity.ERROR))
        is_valid = (critical_count == 0)

        fe_cats = {ErrorCategory.JSX_ERROR, ErrorCategory.REACT_SYNTAX, ErrorCategory.NPM_DEPENDENCY}
        frontend_errors: List[str] = []
        frontend_warnings: List[str] = []
        backend_errors: List[str] = []
        backend_warnings: List[str] = []

        for e in errors:
            is_fe = e.category in fe_cats or (e.file_path or "").startswith("frontend/")
            is_crit = e.severity in (ErrorSeverity.CRITICAL, ErrorSeverity.ERROR)
            if is_fe:
                (frontend_errors if is_crit else frontend_warnings).append(e.message)
            else:
                (backend_errors if is_crit else backend_warnings).append(e.message)

        result_dict = {
            "project_name": slug,
            "is_valid": is_valid,
            "total_issues": len(errors),
            "critical_errors": critical_count,
            "errors": [e.to_dict() for e in errors],
            "frontend_errors": frontend_errors,
            "frontend_warnings": frontend_warnings,
            "backend_errors": backend_errors,
            "backend_warnings": backend_warnings,
        }

        # Write to log manager
        log_manager.write_validation_log(slug, result_dict)

        return result_dict


error_detector = ErrorDetector()
