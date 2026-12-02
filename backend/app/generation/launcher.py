"""
Launcher Module for BizForge AI Generated Applications.
Provides safe, controlled local process execution to run the generated
backend and frontend, check liveness, persist across sessions, and stop running instances.
"""
from __future__ import annotations

import ctypes
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, Optional, Set
import httpx

from app.generation.file_manager import file_manager, sanitize_project_name
from app.generation.log_manager import log_manager
from app.schemas.phase8 import AppStatusLabel, DetailedAppStatus


# ---------------------------------------------------------------------------
# Windows Process Creation Flags & PID Management
# ---------------------------------------------------------------------------

def _get_creation_flags() -> int:
    """Return process creation flags that detach the child from the parent's console & job object."""
    if sys.platform != "win32":
        return 0
    # DETACHED_PROCESS (0x00000008)
    # CREATE_NEW_PROCESS_GROUP (0x00000200)
    # CREATE_BREAKAWAY_FROM_JOB (0x01000000) - allows child to survive parent Job Object closure
    return 0x00000008 | 0x00000200 | 0x01000000


def _get_fallback_creation_flags() -> int:
    """Fallback if CREATE_BREAKAWAY_FROM_JOB is restricted by system security policy."""
    if sys.platform != "win32":
        return 0
    return 0x00000008 | 0x00000200


def _is_pid_alive(pid: Optional[int]) -> bool:
    """Check whether a process with the given PID is currently alive on the system."""
    if not pid or pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            # PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
            if not handle:
                return False
            try:
                exit_code = ctypes.c_ulong()
                if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    # STILL_ACTIVE = 259
                    return exit_code.value == 259
                return False
            finally:
                ctypes.windll.kernel32.CloseHandle(handle)
        except Exception:
            return False
    else:
        try:
            os.kill(pid, 0)
            return True
        except (OSError, ProcessLookupError):
            return False


def _terminate_pid(pid: Optional[int]) -> bool:
    """Safely and decisively terminate a process and its child processes by PID."""
    if not pid or pid <= 0 or not _is_pid_alive(pid):
        return True

    if sys.platform == "win32":
        try:
            # /T terminates process and any child processes, /F forces termination
            res = subprocess.run(
                ["taskkill", "/PID", str(pid), "/T", "/F"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            time.sleep(0.3)
            return not _is_pid_alive(pid)
        except Exception:
            pass

    # POSIX / Fallback
    try:
        os.kill(pid, signal.SIGTERM)
        time.sleep(0.5)
        if _is_pid_alive(pid):
            os.kill(pid, signal.SIGKILL)
        return not _is_pid_alive(pid)
    except Exception:
        return not _is_pid_alive(pid)


# ---------------------------------------------------------------------------
# Persistent Run Information on Disk (.run_info.json)
# ---------------------------------------------------------------------------

def _get_run_info_file(project_name: str) -> Path:
    slug = sanitize_project_name(project_name)
    project_dir = file_manager.get_project_dir(slug)
    return project_dir / ".run_info.json"


def _load_run_info(project_name: str) -> Dict[str, Any]:
    try:
        path = _get_run_info_file(project_name)
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_run_info(project_name: str, data: Dict[str, Any]) -> None:
    try:
        path = _get_run_info_file(project_name)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass


def _clear_run_info(project_name: str) -> None:
    try:
        path = _get_run_info_file(project_name)
        if path.exists():
            path.unlink(missing_ok=True)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Port Resolution Helper
# ---------------------------------------------------------------------------

def _find_free_port(preferred: int, exclude_ports: Optional[Set[int]] = None) -> int:
    """Return *preferred* if it is free, otherwise find the next available port.

    Checks direct socket binding without SO_REUSEADDR to avoid Windows port hijacking.
    """
    if exclude_ports is None:
        exclude_ports = set()

    for candidate in range(preferred, preferred + 50):
        if candidate in exclude_ports:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", candidate))
                return candidate
            except OSError:
                continue

    # Fallback: let OS assign an ephemeral port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# ---------------------------------------------------------------------------
# Process Manager
# ---------------------------------------------------------------------------

class ProcessManager:
    """Tracks and manages running processes for generated applications.

    Combines an in-memory active process table with disk-persisted metadata (.run_info.json)
    so applications can survive parent process exits, server restarts, and status probes
    from any process.
    """

    def __init__(self) -> None:
        self._processes: Dict[str, Dict[str, Any]] = {}
        self._project_states: Dict[str, str] = {}
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Backend Launch
    # ------------------------------------------------------------------

    def launch_backend(self, project_name: str, port: int = 8010) -> Dict[str, Any]:
        """Launch the generated FastAPI backend then start the React frontend."""
        slug = sanitize_project_name(project_name)
        project_dir = file_manager.get_project_dir(slug)
        backend_dir = project_dir / "backend"
        main_file = backend_dir / "app" / "main.py"

        if not main_file.exists():
            return {"success": False, "error": f"Backend main.py not found in {backend_dir}"}

        # Check if backend is already alive and healthy
        current_status = self.get_status(slug)
        if current_status.get("running") and current_status.get("healthy"):
            backend_port = current_status.get("port", port)
            backend_result = {
                "success": True,
                "message": f"Application '{slug}' is already running and healthy.",
                "project_name": slug,
                "url": current_status.get("url"),
                "docs_url": current_status.get("docs_url"),
                "port": backend_port,
                "pid": current_status.get("pid"),
                "healthy": True,
                "frontend_url": current_status.get("frontend_url"),
                "frontend_port": current_status.get("frontend_port"),
                "frontend_pid": current_status.get("frontend_pid"),
                "frontend_running": current_status.get("frontend_running", False),
                "frontend_healthy": current_status.get("frontend_healthy", False),
            }
            return backend_result

        # If a dead or stale instance exists, clean it up first
        if current_status.get("pid") and not _is_pid_alive(current_status.get("pid")):
            self.stop_project(slug)

        # Resolve an actually-free backend port
        backend_port = _find_free_port(port)

        with self._lock:
            backend_result = self._start_backend_process(slug, backend_dir, backend_port)
            if not backend_result.get("success"):
                return backend_result

        # Launch the React frontend (passes backend_port so frontend .env connects correctly)
        frontend_result = self.launch_frontend(slug, backend_port=backend_port)

        # Merge results & persist .run_info.json
        if frontend_result.get("success"):
            backend_result["frontend_url"] = frontend_result["frontend_url"]
            backend_result["frontend_port"] = frontend_result["frontend_port"]
            backend_result["frontend_pid"] = frontend_result.get("pid")
            backend_result["frontend_running"] = frontend_result.get("healthy", False)
            backend_result["frontend_healthy"] = frontend_result.get("healthy", False)
        else:
            backend_result["frontend_url"] = None
            backend_result["frontend_port"] = None
            backend_result["frontend_pid"] = None
            backend_result["frontend_running"] = False
            backend_result["frontend_healthy"] = False
            backend_result["frontend_error"] = frontend_result.get("error", "Unknown frontend error")

        # Persist complete run info to disk
        run_data = {
            "project_name": slug,
            "backend_pid": backend_result.get("pid"),
            "backend_port": backend_port,
            "backend_url": backend_result.get("url"),
            "backend_docs_url": backend_result.get("docs_url"),
            "frontend_pid": frontend_result.get("pid"),
            "frontend_port": frontend_result.get("frontend_port"),
            "frontend_url": frontend_result.get("frontend_url"),
            "launched_at": time.time(),
        }
        _save_run_info(slug, run_data)

        return backend_result

    def _start_backend_process(
        self, project_name: str, backend_dir: Path, port: int
    ) -> Dict[str, Any]:
        """Internal helper: spawn the uvicorn process and probe health."""
        python_exe = sys.executable
        cmd = [
            python_exe,
            "-m",
            "uvicorn",
            "app.main:app",
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ]

        log_file = backend_dir / "app_run.log"
        pid_file = backend_dir / "backend.pid"

        flags = _get_creation_flags()
        proc: Optional[subprocess.Popen] = None
        out_handle = None

        try:
            out_handle = open(log_file, "a", encoding="utf-8")
            try:
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(backend_dir),
                    stdin=subprocess.DEVNULL,
                    stdout=out_handle,
                    stderr=out_handle,
                    creationflags=flags,
                )
            except OSError:
                # Fallback without breakaway flag if system security blocks it
                proc = subprocess.Popen(
                    cmd,
                    cwd=str(backend_dir),
                    stdin=subprocess.DEVNULL,
                    stdout=out_handle,
                    stderr=out_handle,
                    creationflags=_get_fallback_creation_flags(),
                )

            # Persist backend PID file
            try:
                pid_file.write_text(str(proc.pid), encoding="utf-8")
            except Exception:
                pass

            self._processes[project_name] = {
                "process": proc,
                "log_handle": out_handle,
                "port": port,
                "url": f"http://localhost:{port}",
                "docs_url": f"http://localhost:{port}/docs",
                "pid": proc.pid,
                "pid_file": pid_file,
            }
        except Exception as exc:
            if out_handle:
                try:
                    out_handle.close()
                except Exception:
                    pass
            return {"success": False, "error": f"Failed to launch backend process: {exc}"}

        # Probe health endpoint (up to ~3.5 s)
        is_healthy = False
        for _ in range(12):
            time.sleep(0.3)
            if proc.poll() is not None:
                err_text = ""
                try:
                    if log_file.exists():
                        with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                            err_text = f.read()[-600:]
                except Exception:
                    pass
                return {
                    "success": False,
                    "error": f"Backend process exited early (code {proc.returncode}). {err_text}".strip(),
                }
            try:
                with httpx.Client(timeout=1.0) as client:
                    probe = client.get(f"http://127.0.0.1:{port}/api/health")
                    if probe.status_code == 200:
                        is_healthy = True
                        break
            except Exception:
                continue

        return {
            "success": True,
            "message": f"Backend started on port {port}.",
            "url": f"http://localhost:{port}",
            "docs_url": f"http://localhost:{port}/docs",
            "port": port,
            "pid": proc.pid,
            "healthy": is_healthy,
        }

    # ------------------------------------------------------------------
    # Frontend Launch
    # ------------------------------------------------------------------

    def launch_frontend(
        self, project_name: str, preferred_port: int = 5180, backend_port: int = 8010
    ) -> Dict[str, Any]:
        """Start the Vite/React dev server for the generated frontend."""
        slug = sanitize_project_name(project_name)
        project_dir = file_manager.get_project_dir(slug)
        frontend_dir = project_dir / "frontend"
        package_json = frontend_dir / "package.json"

        if not package_json.exists():
            return {
                "success": False,
                "error": f"Frontend package.json not found in {frontend_dir}",
            }

        # Ensure node_modules is present (use Windows junction if sibling exists for instant setup)
        node_modules = frontend_dir / "node_modules"
        if not node_modules.exists():
            sibling_candidates = [
                project_dir.parent / "Smart-Inventory-Manager" / "frontend" / "node_modules",
                project_dir.parent / "portfolio" / "frontend" / "node_modules",
                project_dir.parent / "Alex-Developer-Portfolio" / "frontend" / "node_modules",
            ]
            linked = False
            for cand in sibling_candidates:
                if cand.exists() and cand.is_dir():
                    try:
                        res = subprocess.run(
                            f'cmd /c mklink /J "{node_modules}" "{cand}"',
                            shell=True,
                            capture_output=True,
                            text=True,
                        )
                        if res.returncode == 0 and node_modules.exists():
                            linked = True
                            break
                    except Exception:
                        pass

            if not linked and not node_modules.exists():
                try:
                    install_log = frontend_dir / "npm_install.log"
                    with open(install_log, "w", encoding="utf-8") as fh:
                        result = subprocess.run(
                            ["npm.cmd", "install"],
                            cwd=str(frontend_dir),
                            stdout=fh,
                            stderr=fh,
                            timeout=180,
                        )
                    if result.returncode != 0:
                        return {
                            "success": False,
                            "error": "npm install failed; check frontend/npm_install.log",
                        }
                except FileNotFoundError:
                    return {
                        "success": False,
                        "error": "npm.cmd not found — make sure Node.js is installed and on PATH.",
                    }
                except subprocess.TimeoutExpired:
                    return {"success": False, "error": "npm install timed out after 180 s."}

        fe_key = f"{slug}:frontend"

        with self._lock:
            existing_fe = self._processes.get(fe_key)
            if existing_fe and existing_fe.get("process") and existing_fe["process"].poll() is None:
                return {
                    "success": True,
                    "message": "Frontend already running.",
                    "frontend_url": existing_fe["frontend_url"],
                    "frontend_port": existing_fe["frontend_port"],
                    "pid": existing_fe.get("pid"),
                    "healthy": True,
                }

            # Find a free port for the frontend, avoiding conflict with backend port
            fe_port = _find_free_port(preferred_port, exclude_ports={backend_port})

            # Write frontend .env for persistent configuration
            env_file = frontend_dir / ".env"
            try:
                env_file.write_text(
                    f"VITE_API_BASE_URL=http://localhost:{backend_port}/api\n"
                    f"VITE_PORT={fe_port}\n",
                    encoding="utf-8",
                )
            except Exception:
                pass

            fe_log_file = frontend_dir / "frontend_run.log"
            fe_pid_file = frontend_dir / "frontend.pid"
            flags = _get_creation_flags()
            fe_proc: Optional[subprocess.Popen] = None
            fe_out = None

            try:
                fe_out = open(fe_log_file, "a", encoding="utf-8")
                env = os.environ.copy()
                env["VITE_API_BASE_URL"] = f"http://localhost:{backend_port}/api"
                env["PORT"] = str(fe_port)

                try:
                    fe_proc = subprocess.Popen(
                        ["npm.cmd", "run", "dev", "--", "--port", str(fe_port), "--host", "127.0.0.1"],
                        cwd=str(frontend_dir),
                        stdin=subprocess.DEVNULL,
                        stdout=fe_out,
                        stderr=fe_out,
                        env=env,
                        creationflags=flags,
                    )
                except OSError:
                    fe_proc = subprocess.Popen(
                        ["npm.cmd", "run", "dev", "--", "--port", str(fe_port), "--host", "127.0.0.1"],
                        cwd=str(frontend_dir),
                        stdin=subprocess.DEVNULL,
                        stdout=fe_out,
                        stderr=fe_out,
                        env=env,
                        creationflags=_get_fallback_creation_flags(),
                    )

                try:
                    fe_pid_file.write_text(str(fe_proc.pid), encoding="utf-8")
                except Exception:
                    pass

                self._processes[fe_key] = {
                    "process": fe_proc,
                    "log_handle": fe_out,
                    "frontend_port": fe_port,
                    "frontend_url": f"http://localhost:{fe_port}",
                    "pid": fe_proc.pid,
                    "pid_file": fe_pid_file,
                }
            except Exception as exc:
                if fe_out:
                    try:
                        fe_out.close()
                    except Exception:
                        pass
                return {"success": False, "error": f"Failed to launch frontend process: {exc}"}

        # Probe Vite dev server (up to ~15 s)
        is_fe_healthy = False
        for _ in range(30):
            time.sleep(0.5)
            if fe_proc.poll() is not None:
                err_text = ""
                try:
                    if fe_log_file.exists():
                        with open(fe_log_file, "r", encoding="utf-8", errors="ignore") as f:
                            err_text = f.read()[-800:]
                except Exception:
                    pass
                return {
                    "success": False,
                    "error": f"Frontend process exited early (code {fe_proc.returncode}). {err_text}".strip(),
                }
            try:
                with httpx.Client(timeout=1.0) as client:
                    probe = client.get(f"http://127.0.0.1:{fe_port}")
                    if probe.status_code in (200, 304):
                        is_fe_healthy = True
                        break
            except Exception:
                continue

        return {
            "success": True,
            "message": f"Frontend started on port {fe_port}.",
            "frontend_url": f"http://localhost:{fe_port}",
            "frontend_port": fe_port,
            "pid": fe_proc.pid,
            "healthy": is_fe_healthy,
        }

    # ------------------------------------------------------------------
    # Stop Project
    # ------------------------------------------------------------------

    def stop_project(self, project_name: str) -> Dict[str, Any]:
        """Stop only the requested generated application without affecting any other project."""
        slug = sanitize_project_name(project_name)
        stopped_pids = []
        errors = []

        # Read disk run info to find PIDs even if this process didn't spawn them
        disk_info = _load_run_info(slug)
        pids_to_stop = set()

        if disk_info.get("backend_pid"):
            pids_to_stop.add(disk_info["backend_pid"])
        if disk_info.get("frontend_pid"):
            pids_to_stop.add(disk_info["frontend_pid"])

        # Also collect in-memory process PIDs
        for key in [slug, f"{slug}:frontend"]:
            with self._lock:
                proc_info = self._processes.get(key)
                if proc_info:
                    if proc_info.get("pid"):
                        pids_to_stop.add(proc_info["pid"])
                    proc = proc_info.get("process")
                    if proc and proc.pid:
                        pids_to_stop.add(proc.pid)
                    log_handle = proc_info.get("log_handle")
                    if log_handle:
                        try:
                            log_handle.close()
                        except Exception:
                            pass
                    self._processes.pop(key, None)

        # Terminate each PID
        for pid in pids_to_stop:
            try:
                if _is_pid_alive(pid):
                    _terminate_pid(pid)
                    stopped_pids.append(pid)
            except Exception as exc:
                errors.append(f"PID {pid}: {exc}")

        # Clean up .run_info.json on disk
        _clear_run_info(slug)

        if errors:
            return {"success": False, "error": "; ".join(errors)}
        return {
            "success": True,
            "message": f"Stopped application '{slug}' (PIDs: {stopped_pids}).",
            "stopped_pids": stopped_pids,
        }

    # ------------------------------------------------------------------
    # Restart Project
    # ------------------------------------------------------------------

    def restart_project(self, project_name: str, port: int = 8010) -> Dict[str, Any]:
        """Stop and restart only the requested project."""
        slug = sanitize_project_name(project_name)
        self.stop_project(slug)
        time.sleep(0.5)
        return self.launch_backend(slug, port=port)

    # ------------------------------------------------------------------
    # Status Probe
    # ------------------------------------------------------------------

    def get_status(self, project_name: str) -> Dict[str, Any]:
        """Return comprehensive health and status for backend and frontend processes.

        Verifies actual Windows process availability (via PID check) and HTTP response.
        Loads persisted .run_info.json if called from a different process or after restart.
        """
        slug = sanitize_project_name(project_name)

        with self._lock:
            be_info = self._processes.get(slug)
            fe_info = self._processes.get(f"{slug}:frontend")

        # Load persisted disk metadata if in-memory is missing
        disk_info = _load_run_info(slug)

        # --- Backend Evaluation ---
        be_pid = None
        be_port = None
        be_url = None
        docs_url = None

        if be_info:
            be_pid = be_info.get("pid") or getattr(be_info.get("process"), "pid", None)
            be_port = be_info.get("port")
            be_url = be_info.get("url")
            docs_url = be_info.get("docs_url")
        elif disk_info:
            be_pid = disk_info.get("backend_pid")
            be_port = disk_info.get("backend_port", 8010)
            be_url = disk_info.get("backend_url", f"http://localhost:{be_port}")
            docs_url = disk_info.get("backend_docs_url", f"http://localhost:{be_port}/docs")

        be_alive = _is_pid_alive(be_pid)
        be_healthy = False

        if be_port:
            for _ in range(2):
                try:
                    with httpx.Client(timeout=2.0) as client:
                        res = client.get(f"http://127.0.0.1:{be_port}/api/health")
                        if res.status_code == 200:
                            be_healthy = True
                            be_alive = True
                            break
                except Exception:
                    time.sleep(0.2)

        be_running = be_alive or be_healthy

        # --- Frontend Evaluation ---
        fe_pid = None
        fe_port = None
        fe_url = None

        if fe_info:
            fe_pid = fe_info.get("pid") or getattr(fe_info.get("process"), "pid", None)
            fe_port = fe_info.get("frontend_port")
            fe_url = fe_info.get("frontend_url")
        elif disk_info:
            fe_pid = disk_info.get("frontend_pid")
            fe_port = disk_info.get("frontend_port", 5180)
            fe_url = disk_info.get("frontend_url", f"http://localhost:{fe_port}")

        fe_alive = _is_pid_alive(fe_pid)
        fe_healthy = False

        if fe_port:
            for _ in range(2):
                try:
                    with httpx.Client(timeout=2.0) as client:
                        probe = client.get(f"http://127.0.0.1:{fe_port}")
                        if probe.status_code in (200, 304):
                            fe_healthy = True
                            fe_alive = True
                            break
                except Exception:
                    time.sleep(0.2)

        fe_running = fe_alive or fe_healthy

        # --- Overall Status ---
        overall_running = be_running or fe_running
        overall_healthy = (be_healthy or not be_port) and (fe_healthy or not fe_port) and overall_running

        # Clean up stale disk info if records exist but processes are dead
        if disk_info and not overall_running:
            _clear_run_info(slug)

        status_str = "online" if overall_healthy else ("starting" if overall_running else "stopped")

        # Sync state
        if overall_healthy:
            self._project_states[slug] = AppStatusLabel.RUNNING.value
        elif overall_running:
            self._project_states[slug] = AppStatusLabel.STARTING.value
        elif self._project_states.get(slug) != AppStatusLabel.FAILED.value:
            self._project_states[slug] = AppStatusLabel.STOPPED.value

        return {
            "project_name": slug,
            "running": overall_running,
            "healthy": overall_healthy,
            "status": status_str,
            # Backend
            "url": be_url if be_running else None,
            "docs_url": docs_url if be_running else None,
            "port": be_port if be_running else None,
            "pid": be_pid if be_alive else None,
            "backend_running": be_running,
            "backend_healthy": be_healthy,
            # Frontend
            "frontend_url": fe_url if fe_running else None,
            "frontend_port": fe_port if fe_running else None,
            "frontend_pid": fe_pid if fe_alive else None,
            "frontend_running": fe_running,
            "frontend_healthy": fe_healthy,
        }

    # ------------------------------------------------------------------
    # Enhanced Phase 8 Launch with Pre-flight Validation & Status
    # ------------------------------------------------------------------

    def launch_with_validation(
        self,
        project_name: str,
        port: int = 8010,
        auto_install_deps: bool = True,
    ) -> Dict[str, Any]:
        """
        Phase 8 pre-flight launch:
        1. Checks and installs missing declared dependencies (installing_deps)
        2. Executes pre-flight validation (validating)
        3. If critical validation errors exist, marks as failed and aborts launch
        4. Launches backend and frontend processes (starting)
        5. Probes health; if failure, transitions to failed and logs crash details
        """
        slug = sanitize_project_name(project_name)
        project_dir = file_manager.get_project_dir(slug)

        from app.generation.dependency_manager import dependency_manager
        from app.generation.error_detector import error_detector

        # 1. Dependency verification & installation
        self._project_states[slug] = AppStatusLabel.INSTALLING_DEPS.value
        log_manager.append_log(slug, "runtime", "Launch initiated: checking dependencies...")

        if auto_install_deps:
            py_res = dependency_manager.install_python_deps(project_dir)
            if not py_res.get("success"):
                log_manager.append_log(slug, "runtime", f"Python dependency install warning: {py_res.get('error')}")

            # Check node dependencies
            fe_dir = project_dir / "frontend"
            if fe_dir.exists() and (fe_dir / "package.json").exists():
                node_res = dependency_manager.install_node_deps(project_dir)
                if not node_res.get("success"):
                    log_manager.append_log(slug, "runtime", f"Node dependency install warning: {node_res.get('error')}")

        # 2. Static validation
        self._project_states[slug] = AppStatusLabel.VALIDATING.value
        log_manager.append_log(slug, "runtime", "Running pre-flight static validation...")
        val_res = error_detector.run_full_validation(project_dir)

        if not val_res.get("is_valid", False):
            critical_errors = [e for e in val_res.get("errors", []) if e.get("severity") in ("critical", "error")]
            if critical_errors:
                self._project_states[slug] = AppStatusLabel.FAILED.value
                err_summary = "; ".join([e.get("message", "") for e in critical_errors[:3]])
                log_manager.append_log(slug, "runtime", f"Launch aborted due to critical validation errors: {err_summary}")
                return {
                    "success": False,
                    "status_label": AppStatusLabel.FAILED.value,
                    "error": f"Pre-flight validation failed: {err_summary}",
                    "validation": val_res,
                }

        # 3. Process execution
        self._project_states[slug] = AppStatusLabel.STARTING.value
        log_manager.append_log(slug, "runtime", f"Starting processes on base port {port}...")
        launch_res = self.launch_backend(slug, port=port)

        if not launch_res.get("success"):
            self._project_states[slug] = AppStatusLabel.FAILED.value
            err_msg = launch_res.get("error", "Process startup failure")
            log_manager.append_log(slug, "runtime", f"Process launch failed: {err_msg}")
            return {
                "success": False,
                "status_label": AppStatusLabel.FAILED.value,
                "error": err_msg,
                "launch_details": launch_res,
            }

        # 4. Final health probe
        status_info = self.get_status(slug)
        if status_info.get("healthy"):
            self._project_states[slug] = AppStatusLabel.RUNNING.value
            log_manager.append_log(slug, "runtime", f"Application '{slug}' successfully running and healthy.")
        elif status_info.get("running"):
            # Partially running or starting up
            self._project_states[slug] = AppStatusLabel.RUNNING.value if status_info.get("backend_healthy") else AppStatusLabel.STARTING.value
        else:
            self._project_states[slug] = AppStatusLabel.FAILED.value
            log_manager.append_log(slug, "runtime", f"Application '{slug}' processes exited unexpectedly after launch.")

        launch_res["status_label"] = self._project_states[slug]
        return launch_res

    def get_detailed_status(self, project_name: str) -> Dict[str, Any]:
        """Return enhanced Phase 8 application status including error counts and state label."""
        slug = sanitize_project_name(project_name)
        base_status = self.get_status(slug)

        # Get validation records
        val_path = file_manager.get_project_dir(slug) / ".validation.json"
        errors_count = 0
        last_validated = None
        if val_path.exists():
            try:
                with open(val_path, "r", encoding="utf-8") as f:
                    vdata = json.load(f)
                    errors_count = len(vdata.get("errors", []))
                    last_validated = datetime.fromtimestamp(val_path.stat().st_mtime).isoformat()
            except Exception:
                pass

        # Get repair history
        rep_history = log_manager.get_repair_history(slug)
        last_repair = rep_history.last_updated if rep_history.repairs else None

        # Determine status label
        recorded_label = self._project_states.get(slug)
        if base_status.get("healthy"):
            label = AppStatusLabel.RUNNING
        elif base_status.get("running"):
            label = AppStatusLabel.STARTING
        elif recorded_label == AppStatusLabel.FAILED.value:
            label = AppStatusLabel.FAILED
        elif recorded_label == AppStatusLabel.RESTARTING.value:
            label = AppStatusLabel.RESTARTING
        else:
            label = AppStatusLabel.STOPPED

        detailed = DetailedAppStatus(
            project_name=slug,
            status_label=label,
            running=base_status.get("running", False),
            healthy=base_status.get("healthy", False),
            backend_port=base_status.get("port"),
            frontend_port=base_status.get("frontend_port"),
            backend_pid=base_status.get("pid"),
            frontend_pid=base_status.get("frontend_pid"),
            backend_url=base_status.get("url"),
            frontend_url=base_status.get("frontend_url"),
            errors_count=errors_count,
            last_validated=last_validated,
            last_repair=last_repair,
        )
        return detailed.to_dict()


process_manager = ProcessManager()
