"""
Universal Code and Project Validation Module for BizForge AI.
Performs:
  - Backend: Python AST parsing, local module import resolution, FastAPI entry-point checks.
  - Frontend: Babel AST parsing (when Node + @babel/parser are available) with fallback
    to bracket/JSX checks, undefined JSX identifier/component checks, unresolved template
    placeholder detection, relative import path verification, export & entry-point checks,
    and package.json schema/script validation.
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


PLACEHOLDER_PATTERN = re.compile(r"\{(?:project_name|app_name|slug|project_plan|description)\}")
RELATIVE_IMPORT_PATTERN = re.compile(
    r"""(?:import|export)\s+(?:[\s\S]*?\s+from\s+)?['"](\.[^'"]+)['"]"""
)

_HERE = Path(__file__).resolve().parent
_JSX_CHECKER_SCRIPT = _HERE / "jsx_ast_checker.cjs"
_DEFAULT_PARSER_PATH = _HERE.parent.parent.parent / "frontend" / "node_modules" / "@babel" / "parser"


def _find_node_and_parser() -> Tuple[Optional[str], Optional[str]]:
    """Locate node executable and @babel/parser if available in the workspace."""
    node_exe = shutil.which("node")
    if not node_exe or not _JSX_CHECKER_SCRIPT.exists():
        return None, None
    if _DEFAULT_PARSER_PATH.exists():
        return node_exe, str(_DEFAULT_PARSER_PATH)
    return None, None


def _resolve_relative_import(importer_path: str, import_spec: str) -> List[str]:
    """Resolve a JS/JSX relative import specifier to candidate project-relative paths."""
    base_dir = importer_path.rsplit("/", 1)[0] if "/" in importer_path else ""
    parts = (f"{base_dir}/{import_spec}" if base_dir else import_spec).split("/")
    norm: List[str] = []
    for part in parts:
        if part == "..":
            if norm:
                norm.pop()
        elif part not in ("", "."):
            norm.append(part)
    rel = "/".join(norm)
    return [
        rel,
        f"{rel}.js",
        f"{rel}.jsx",
        f"{rel}.ts",
        f"{rel}.tsx",
        f"{rel}/index.js",
        f"{rel}/index.jsx",
        f"{rel}/index.ts",
        f"{rel}/index.tsx",
    ]


def run_jsx_ast_checker(js_files: List[Dict[str, str]]) -> Optional[List[Dict[str, Any]]]:
    """
    Run the single-invocation Node @babel/parser AST checker on JS/JSX/TS/TSX files.
    Returns list of issue dicts if Node + @babel/parser are available, or None if unavailable.
    """
    if not js_files:
        return []
    node_exe, parser_path = _find_node_and_parser()
    if not node_exe or not parser_path:
        return None
    try:
        proc = subprocess.run(
            [node_exe, str(_JSX_CHECKER_SCRIPT)],
            input=json.dumps({"files": js_files, "parser_path": parser_path}),
            capture_output=True,
            text=True,
            timeout=20,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        payload = json.loads(proc.stdout)
        if payload.get("ok"):
            return payload.get("issues", [])
    except Exception:
        return None
    return None


class ValidationResult:
    def __init__(
        self,
        is_valid: bool,
        errors: List[str],
        warnings: List[str],
        stats: Dict[str, Any],
        frontend_errors: Optional[List[str]] = None,
        frontend_warnings: Optional[List[str]] = None,
        backend_errors: Optional[List[str]] = None,
        backend_warnings: Optional[List[str]] = None,
        issues: Optional[List[Dict[str, Any]]] = None,
    ) -> None:
        self.is_valid = is_valid
        self.errors = errors
        self.warnings = warnings
        self.stats = stats
        self.frontend_errors = frontend_errors if frontend_errors is not None else []
        self.frontend_warnings = frontend_warnings if frontend_warnings is not None else []
        self.backend_errors = backend_errors if backend_errors is not None else []
        self.backend_warnings = backend_warnings if backend_warnings is not None else []
        self.issues = issues if issues is not None else []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "frontend_errors": self.frontend_errors,
            "frontend_warnings": self.frontend_warnings,
            "backend_errors": self.backend_errors,
            "backend_warnings": self.backend_warnings,
            "issues": self.issues,
            "stats": self.stats,
        }


class CodeValidator:
    """Validates files and project structure in generated code."""

    @staticmethod
    def validate_python_code(code: str, filename: str = "<string>") -> List[str]:
        """Validate Python code using AST parsing."""
        errors: List[str] = []
        try:
            ast.parse(code, filename=filename)
        except SyntaxError as e:
            errors.append(f"Python Syntax Error in {filename} (line {e.lineno}, col {e.offset}): {e.msg}")
        except Exception as e:
            errors.append(f"Python Validation Error in {filename}: {str(e)}")
        return errors

    @staticmethod
    def validate_python_local_imports(
        code: str, filename: str, all_file_paths: set[str]
    ) -> List[Dict[str, Any]]:
        """Verify local `app.*` imports resolve to files present in the generated project."""
        issues: List[Dict[str, Any]] = []
        try:
            tree = ast.parse(code, filename=filename)
        except SyntaxError:
            return issues

        for node in ast.walk(tree):
            modules_to_check: List[Tuple[str, int]] = []
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module == "app" or node.module.startswith("app."):
                    modules_to_check.append((node.module, node.lineno))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "app" or alias.name.startswith("app."):
                        modules_to_check.append((alias.name, node.lineno))

            for mod_name, lineno in modules_to_check:
                rel_mod = mod_name.replace(".", "/")
                candidates = [
                    f"backend/{rel_mod}.py",
                    f"backend/{rel_mod}/__init__.py",
                ]
                if not any(c in all_file_paths for c in candidates):
                    issues.append({
                        "file_path": filename,
                        "line_number": lineno,
                        "severity": "critical",
                        "category": "import_error",
                        "scope": "backend",
                        "message": f"Missing local Python module '{mod_name}' imported in {filename} (line {lineno})",
                    })
        return issues

    @staticmethod
    def validate_backend_entry_point(code: str, filename: str = "backend/app/main.py") -> List[Dict[str, Any]]:
        """Verify backend/app/main.py defines or imports a FastAPI `app` object."""
        issues: List[Dict[str, Any]] = []
        try:
            tree = ast.parse(code, filename=filename)
        except SyntaxError:
            return issues

        has_app = False
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "app":
                        has_app = True
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if (alias.asname or alias.name) == "app":
                        has_app = True
        if not has_app:
            issues.append({
                "file_path": filename,
                "line_number": 1,
                "severity": "critical",
                "category": "startup_failure",
                "scope": "backend",
                "message": f"FastAPI 'app' instance not defined or exported in {filename}",
            })
        return issues

    @staticmethod
    def validate_json_code(code: str, filename: str = "<string>") -> List[str]:
        """Validate JSON formatting."""
        errors: List[str] = []
        try:
            json.loads(code)
        except json.JSONDecodeError as e:
            errors.append(f"JSON Syntax Error in {filename} (line {e.lineno}, col {e.colno}): {e.msg}")
        except Exception as e:
            errors.append(f"JSON Validation Error in {filename}: {str(e)}")
        return errors

    @staticmethod
    def validate_package_json(code: str, filename: str = "frontend/package.json") -> List[Dict[str, Any]]:
        """Validate package.json structure, required scripts, and React dependencies."""
        issues: List[Dict[str, Any]] = []
        try:
            data = json.loads(code)
        except Exception:
            return issues  # JSON syntax error already reported by validate_json_code

        if not isinstance(data, dict):
            issues.append({
                "file_path": filename,
                "line_number": 1,
                "severity": "critical",
                "category": "config",
                "scope": "frontend",
                "message": f"{filename} must be a JSON object.",
            })
            return issues

        scripts = data.get("scripts") or {}
        for req_script in ("dev", "build"):
            if req_script not in scripts:
                issues.append({
                    "file_path": filename,
                    "line_number": 1,
                    "severity": "critical",
                    "category": "config",
                    "scope": "frontend",
                    "message": f"{filename} missing required script '{req_script}'.",
                })

        deps = data.get("dependencies") or {}
        for req_dep in ("react", "react-dom"):
            if req_dep not in deps:
                issues.append({
                    "file_path": filename,
                    "line_number": 1,
                    "severity": "critical",
                    "category": "npm_dependency",
                    "scope": "frontend",
                    "message": f"{filename} missing required dependency '{req_dep}'.",
                })

        return issues

    @staticmethod
    def validate_jsx_code(code: str, filename: str = "<string>") -> List[str]:
        """Basic balance check for braces, parentheses, and brackets in JS/JSX files."""
        errors: List[str] = []
        stack = []
        pairs = {")": "(", "}": "{", "]": "["}

        in_single_quote = False
        in_double_quote = False
        in_template_lit = False
        escape = False

        for idx, char in enumerate(code):
            if escape:
                escape = False
                continue
            if char == "\\":
                escape = True
                continue

            if char == "'" and not in_double_quote and not in_template_lit:
                in_single_quote = not in_single_quote
                continue
            if char == '"' and not in_single_quote and not in_template_lit:
                in_double_quote = not in_double_quote
                continue
            if char == "`" and not in_single_quote and not in_double_quote:
                in_template_lit = not in_template_lit
                continue

            if in_single_quote or in_double_quote or in_template_lit:
                continue

            if char in "({[":
                stack.append((char, idx))
            elif char in ")}]":
                if not stack:
                    errors.append(f"Unmatched closing '{char}' in {filename}")
                    break
                open_char, _ = stack.pop()
                if open_char != pairs[char]:
                    errors.append(f"Mismatched bracket '{char}' expected partner for '{open_char}' in {filename}")
                    break

        if stack and len(errors) == 0:
            errors.append(f"Unclosed '{stack[-1][0]}' in {filename}")

        return errors

    def validate_generated_files(self, files: Dict[str, str]) -> ValidationResult:
        """Validate all files in a generated project dictionary."""
        errors: List[str] = []
        warnings: List[str] = []
        frontend_errors: List[str] = []
        frontend_warnings: List[str] = []
        backend_errors: List[str] = []
        backend_warnings: List[str] = []
        issues: List[Dict[str, Any]] = []

        total_lines = 0
        python_files_count = 0
        frontend_files_count = 0
        all_paths = set(files.keys())

        def _add_issue(
            file_path: str,
            line_number: Optional[int],
            severity: str,
            category: str,
            scope: str,
            message: str,
        ) -> None:
            issues.append({
                "file_path": file_path,
                "line_number": line_number,
                "severity": severity,
                "category": category,
                "scope": scope,
                "message": message,
            })
            if severity in ("critical", "error"):
                errors.append(message)
                if scope == "frontend":
                    frontend_errors.append(message)
                elif scope == "backend":
                    backend_errors.append(message)
            else:
                warnings.append(message)
                if scope == "frontend":
                    frontend_warnings.append(message)
                elif scope == "backend":
                    backend_warnings.append(message)

        # Required files check
        required_files = [
            ("backend/app/main.py", "backend"),
            ("backend/app/core/config.py", "backend"),
            ("backend/requirements.txt", "backend"),
            ("frontend/package.json", "frontend"),
            ("frontend/src/App.jsx", "frontend"),
            ("frontend/src/main.jsx", "frontend"),
            ("README.md", "project"),
        ]

        for req, scope in required_files:
            if req not in files:
                _add_issue(req, None, "critical", "missing_file", scope, f"Missing required project file: '{req}'")

        js_files_for_ast: List[Dict[str, str]] = []

        for file_path, content in files.items():
            lines = content.count("\n") + 1
            total_lines += lines

            if file_path.endswith(".py"):
                python_files_count += 1
                py_errs = self.validate_python_code(content, filename=file_path)
                for msg in py_errs:
                    line_m = re.search(r"line (\d+)", msg)
                    _add_issue(
                        file_path,
                        int(line_m.group(1)) if line_m else None,
                        "critical",
                        "python_syntax",
                        "backend",
                        msg,
                    )
                if not py_errs and file_path.startswith("backend/app/"):
                    for imp_issue in self.validate_python_local_imports(content, file_path, all_paths):
                        _add_issue(**imp_issue)
                if not py_errs and file_path == "backend/app/main.py":
                    for ep_issue in self.validate_backend_entry_point(content, file_path):
                        _add_issue(**ep_issue)

            elif file_path.endswith(".json"):
                json_errs = self.validate_json_code(content, filename=file_path)
                scope = "frontend" if file_path.startswith("frontend/") else "project"
                for msg in json_errs:
                    line_m = re.search(r"line (\d+)", msg)
                    _add_issue(
                        file_path,
                        int(line_m.group(1)) if line_m else None,
                        "critical",
                        "config",
                        scope,
                        msg,
                    )
                if file_path == "frontend/package.json" and not json_errs:
                    for pkg_issue in self.validate_package_json(content, file_path):
                        _add_issue(**pkg_issue)

            elif file_path.endswith((".js", ".jsx", ".ts", ".tsx")):
                frontend_files_count += 1
                js_files_for_ast.append({"path": file_path, "content": content})

                # Unresolved template placeholder check
                for m in PLACEHOLDER_PATTERN.finditer(content):
                    line_no = content[: m.start()].count("\n") + 1
                    _add_issue(
                        file_path,
                        line_no,
                        "critical",
                        "jsx_error",
                        "frontend",
                        f"Unresolved template placeholder '{m.group(0)}' in {file_path} (line {line_no})",
                    )

                # Relative import path check
                for m in RELATIVE_IMPORT_PATTERN.finditer(content):
                    imp_spec = m.group(1)
                    line_no = content[: m.start()].count("\n") + 1
                    candidates = _resolve_relative_import(file_path, imp_spec)
                    if not any(c in all_paths for c in candidates):
                        _add_issue(
                            file_path,
                            line_no,
                            "critical",
                            "import_error",
                            "frontend",
                            f"Missing relative import '{imp_spec}' in {file_path} (line {line_no})",
                        )

            elif file_path.endswith(".html"):
                for m in PLACEHOLDER_PATTERN.finditer(content):
                    line_no = content[: m.start()].count("\n") + 1
                    _add_issue(
                        file_path,
                        line_no,
                        "critical",
                        "config",
                        "frontend",
                        f"Unresolved template placeholder '{m.group(0)}' in {file_path} (line {line_no})",
                    )

        # Entry point import check for frontend/src/main.jsx
        if "frontend/src/main.jsx" in files:
            main_jsx = files["frontend/src/main.jsx"]
            if not re.search(r"""import\s+[\s\S]*?from\s+['"]\./App(?:\.jsx)?['"]""", main_jsx):
                _add_issue(
                    "frontend/src/main.jsx",
                    1,
                    "critical",
                    "import_error",
                    "frontend",
                    "frontend/src/main.jsx does not import './App'.",
                )

        # Real Babel AST check for JS/JSX/TS/TSX (with bracket fallback if Node unavailable)
        ast_issues = run_jsx_ast_checker(js_files_for_ast)
        if ast_issues is not None:
            for item in ast_issues:
                kind = item.get("kind", "syntax")
                cat = "jsx_error" if item.get("file", "").endswith((".jsx", ".tsx")) or kind.startswith("undefined_jsx") else "react_syntax"
                _add_issue(
                    item.get("file", "frontend/src/App.jsx"),
                    item.get("line"),
                    "critical",
                    cat,
                    "frontend",
                    f"{item.get('message')} in {item.get('file')} (line {item.get('line')})",
                )
        else:
            for item in js_files_for_ast:
                for msg in self.validate_jsx_code(item["content"], filename=item["path"]):
                    _add_issue(item["path"], None, "critical", "jsx_error", "frontend", msg)

        stats = {
            "total_files": len(files),
            "total_lines_of_code": total_lines,
            "python_files": python_files_count,
            "frontend_files": frontend_files_count,
        }

        is_valid = len(errors) == 0
        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            stats=stats,
            frontend_errors=frontend_errors,
            frontend_warnings=frontend_warnings,
            backend_errors=backend_errors,
            backend_warnings=backend_warnings,
            issues=issues,
        )


code_validator = CodeValidator()
