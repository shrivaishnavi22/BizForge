"""
Portfolio Website Template Generator.
Generates a complete, runnable developer portfolio application:
- FastAPI backend with SQLite/JSON document store
- Public portfolio showcase (Projects, Skills, Experience, Contact Form)
- Admin portal for adding/editing projects, viewing contact messages
- React 19 + Tailwind CSS frontend
"""
import json
from typing import Any, Dict


def get_portfolio_files(project_name: str = "Developer Portfolio", project_plan: Dict[str, Any] = None) -> Dict[str, str]:
    files: Dict[str, str] = {}

    files[".gitignore"] = (
        "__pycache__/\n"
        "*.py[cod]\n"
        "venv/\n"
        ".env\n"
        ".pytest_cache/\n"
        "node_modules/\n"
        "dist/\n"
        "*.log\n"
        "data/\n"
    )

    files[".env.example"] = (
        f"APP_NAME={project_name}\n"
        "PORT=8010\n"
        "HOST=0.0.0.0\n"
        "SECRET_KEY=portfolio-super-secret-key-32chars-min\n"
        "ALLOW_ORIGINS=http://localhost:5180,http://localhost:5173\n"
    )

    files["README.md"] = f"""# {project_name}

A modern, responsive Developer Portfolio and Content Management System built with **FastAPI**, **React 19**, and **Tailwind CSS**.

## Features

- **Public Showcase**: Hero section, technical skills grid, featured project cards with live demos and GitHub links.
- **Contact Inquiries**: Functional contact form storing messages with email, subject, and timestamp.
- **Admin Dashboard**: Secure administrative portal to manage projects, skills, and read inbound messages.
- **Authentication**: JWT-based authentication for the portfolio owner.
- **Zero Configuration**: Built-in persistent document store fallback so it runs immediately without external databases.

## Quick Start

### 1. Launch Backend & Frontend
```bash
python run_app.py
```
Open **http://localhost:8010** in your browser.

- Default Admin: `admin@example.com` / `admin123`
- Interactive API Docs: `http://localhost:8010/docs`
"""

    files["run_app.py"] = '''"""
Convenience launcher for generated application.
Starts the FastAPI backend which also serves the React frontend at http://localhost:8010
"""
import sys
import subprocess
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"
FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
PORT = 8010
APP_URL = f"http://localhost:{PORT}"


def build_frontend_if_needed():
    dist_index = FRONTEND_DIR / "dist" / "index.html"
    if not dist_index.exists():
        print("  Building React frontend (first run)...")
        result = subprocess.run(
            ["npm.cmd", "run", "build"],
            cwd=str(FRONTEND_DIR),
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print("  Frontend build notice: API-only mode or run npm run build manually.")


def main():
    build_frontend_if_needed()
    print("=" * 60)
    print("  Developer Portfolio Application")
    print(f"  App URL:      {APP_URL}")
    print(f"  API Docs:     {APP_URL}/docs")
    print("  Default Login: admin@example.com / admin123")
    print("=" * 60)

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--app-dir",
        str(BACKEND_DIR),
        "--host",
        "127.0.0.1",
        "--port",
        str(PORT),
    ]
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        print("\\nShutting down application.")


if __name__ == "__main__":
    main()
'''

    # --- BACKEND ---
    files["backend/requirements.txt"] = (
        "fastapi==0.115.5\n"
        "uvicorn[standard]==0.32.1\n"
        "pydantic==2.10.2\n"
        "pydantic-settings==2.6.1\n"
        "httpx==0.28.0\n"
        "python-dotenv==1.0.1\n"
        "pytest==8.3.3\n"
        "pytest-asyncio==0.24.0\n"
    )

    files["backend/app/__init__.py"] = ""
    files["backend/app/api/__init__.py"] = ""
    files["backend/app/core/__init__.py"] = ""
    files["backend/app/models/__init__.py"] = ""

    files["backend/app/core/config.py"] = f'''from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "{project_name}"
    port: int = 8010
    host: str = "0.0.0.0"
    secret_key: str = "portfolio-secret-key-32chars-min-change"
    access_token_expire_minutes: int = 60 * 24
    allow_origins: str = "http://localhost:5180,http://localhost:5173,http://127.0.0.1:5180,http://127.0.0.1:5173"
    allowed_origins: Optional[str] = None

    @property
    def cors_origins(self) -> list[str]:
        raw = self.allowed_origins if self.allowed_origins is not None else self.allow_origins
        return [o.strip() for o in raw.split(",") if o.strip()]

settings = Settings()
'''

    files["backend/app/core/security.py"] = '''import base64
import hashlib
import hmac
import json
import time
from datetime import timedelta
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

def hash_password(password: str) -> str:
    salt = "portfolio_salt_secure_2026"
    return hashlib.sha256((password + salt).encode("utf-8")).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password

def _b64_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")

def _b64_decode(data_str: str) -> bytes:
    padding = "=" * ((4 - len(data_str) % 4) % 4)
    return base64.urlsafe_b64decode((data_str + padding).encode("utf-8"))

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = data.copy()
    exp = int(time.time()) + int((expires_delta or timedelta(minutes=settings.access_token_expire_minutes)).total_seconds())
    payload["exp"] = exp
    hdr_b64 = _b64_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    pld_b64 = _b64_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{hdr_b64}.{pld_b64}".encode("utf-8")
    sig = hmac.new(settings.secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{hdr_b64}.{pld_b64}.{_b64_encode(sig)}"

def get_current_user(token: str = Depends(oauth2_scheme)) -> dict:
    exc = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise exc
        signing_input = f"{parts[0]}.{parts[1]}".encode("utf-8")
        expected_sig = hmac.new(settings.secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(_b64_decode(parts[2]), expected_sig):
            raise exc
        payload = json.loads(_b64_decode(parts[1]).decode("utf-8"))
        if "exp" in payload and time.time() > payload["exp"]:
            raise exc
        return {"email": payload.get("sub"), "role": payload.get("role", "admin"), "name": payload.get("name", "Admin")}
    except Exception:
        raise exc
'''

    files["backend/app/core/database.py"] = '''import json
import os
import threading
import time
from pathlib import Path
import json
from typing import Any, Dict, List, Optional
from app.core.security import hash_password

STORE_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "portfolio_store.json"

DEFAULT_SEED = {
    "users": [
        {
            "id": "u-admin",
            "email": "admin@example.com",
            "name": "Alex Mercer",
            "password_hash": hash_password("admin123"),
            "role": "admin",
            "title": "Full-Stack Software Engineer & Cloud Architect",
            "bio": "Building robust, local-first and enterprise web applications with Python, React, and modern microservices.",
            "github_url": "https://github.com",
            "linkedin_url": "https://linkedin.com",
        }
    ],
    "skills": [
        {"id": "sk-1", "name": "Python & FastAPI", "category": "Backend", "proficiency": 95},
        {"id": "sk-2", "name": "React & TypeScript", "category": "Frontend", "proficiency": 90},
        {"id": "sk-3", "name": "Tailwind CSS", "category": "Frontend", "proficiency": 92},
        {"id": "sk-4", "name": "MongoDB & PostgreSQL", "category": "Database", "proficiency": 88},
        {"id": "sk-5", "name": "Docker & Kubernetes", "category": "DevOps", "proficiency": 82},
        {"id": "sk-6", "name": "Local LLMs & AI Agents", "category": "AI/ML", "proficiency": 85},
    ],
    "projects": [
        {
            "id": "proj-1",
            "title": "BizForge AI",
            "description": "Local-first AI Software Factory generating production-grade full-stack business applications.",
            "tech_stack": ["FastAPI", "React 19", "Ollama", "Tailwind CSS"],
            "live_url": "https://github.com/example/bizforge-ai",
            "repo_url": "https://github.com/example/bizforge-ai",
            "featured": True,
        },
        {
            "id": "proj-2",
            "title": "CloudMetrics Observability",
            "description": "High-throughput telemetry ingestion pipeline and real-time dashboard for distributed systems.",
            "tech_stack": ["Python", "ClickHouse", "React", "Docker"],
            "live_url": "https://example.com/cloudmetrics",
            "repo_url": "https://github.com/example/cloudmetrics",
            "featured": True,
        },
        {
            "id": "proj-3",
            "title": "Smart Logistics Engine",
            "description": "Automated route optimization and inventory tracking application with multi-vendor support.",
            "tech_stack": ["FastAPI", "MongoDB", "React", "MapBox"],
            "live_url": "https://example.com/logistics",
            "repo_url": "https://github.com/example/logistics",
            "featured": False,
        }
    ],
    "messages": [
        {
            "id": "msg-1",
            "name": "Sarah Connor",
            "email": "sarah@techcorp.io",
            "subject": "Senior Full-Stack Architect Opportunity",
            "content": "Hi Alex, we were impressed by your open-source projects and would love to discuss a principal engineering lead role.",
            "created_at": "2026-11-08T10:30:00Z",
            "read": False,
        }
    ]
}

class DocumentStore:
    def __init__(self, file_path: Path = STORE_FILE):
        self.file_path = file_path
        self._lock = threading.Lock()
        self._ensure_storage()

    def _ensure_storage(self):
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.file_path.exists():
            self._write_raw(DEFAULT_SEED)

    def _read_raw(self) -> Dict[str, Any]:
        with self._lock:
            try:
                if not self.file_path.exists():
                    return DEFAULT_SEED.copy()
                with open(self.file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return DEFAULT_SEED.copy()

    def _write_raw(self, data: Dict[str, Any]):
        with self._lock:
            temp_file = self.file_path.with_suffix(".tmp")
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            for attempt in range(5):
                try:
                    os.replace(temp_file, self.file_path)
                    break
                except (PermissionError, OSError):
                    if attempt == 4:
                        with open(self.file_path, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2, ensure_ascii=False)
                        try:
                            if temp_file.exists():
                                temp_file.unlink()
                        except Exception:
                            pass
                        break
                    time.sleep(0.05 * (attempt + 1))

    def find_all(self, collection: str) -> List[Dict[str, Any]]:
        return self._read_raw().get(collection, [])

    def find_one(self, collection: str, key: str, value: Any) -> Optional[Dict[str, Any]]:
        for item in self.find_all(collection):
            if item.get(key) == value:
                return item
        return None

    def insert(self, collection: str, item: Dict[str, Any]) -> Dict[str, Any]:
        data = self._read_raw()
        col = data.setdefault(collection, [])
        col.append(item)
        self._write_raw(data)
        return item

    def update(self, collection: str, key: str, value: Any, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = self._read_raw()
        col = data.get(collection, [])
        for item in col:
            if item.get(key) == value:
                item.update(updates)
                self._write_raw(data)
                return item
        return None

    def delete(self, collection: str, key: str, value: Any) -> bool:
        data = self._read_raw()
        col = data.get(collection, [])
        orig_len = len(col)
        data[collection] = [item for item in col if item.get(key) != value]
        if len(data[collection]) < orig_len:
            self._write_raw(data)
            return True
        return False

db = DocumentStore()
'''

    files["backend/app/models/schemas.py"] = '''from typing import List, Optional
from pydantic import BaseModel, EmailStr

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    role: str
    title: str = ""
    bio: str = ""
    github_url: str = ""
    linkedin_url: str = ""

class SkillCreate(BaseModel):
    name: str
    category: str
    proficiency: int = 80

class SkillUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    proficiency: Optional[int] = None

class ProjectCreate(BaseModel):
    title: str
    description: str
    tech_stack: List[str]
    live_url: str = ""
    repo_url: str = ""
    featured: bool = False

class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    live_url: Optional[str] = None
    repo_url: Optional[str] = None
    featured: Optional[bool] = None

class MessageCreate(BaseModel):
    name: str
    email: EmailStr
    subject: str
    content: str
'''

    files["backend/app/api/routes/__init__.py"] = ""

    files["backend/app/api/routes/auth.py"] = '''from fastapi import APIRouter, HTTPException, status, Depends
from app.core.database import db
from app.core.security import verify_password, create_access_token, get_current_user
from app.models.schemas import LoginRequest

router = APIRouter()

@router.post("/login")
def login(payload: LoginRequest):
    user = db.find_one("users", "email", payload.email)
    if not user or not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token({"sub": user["email"], "role": user["role"], "name": user["name"]})
    return {"access_token": token, "token_type": "bearer", "user": {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]}}

@router.get("/me")
def get_me(user: dict = Depends(get_current_user)):
    user_doc = db.find_one("users", "email", user["email"])
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user_doc["id"], "email": user_doc["email"], "name": user_doc["name"], "role": user_doc["role"], "title": user_doc.get("title", ""), "bio": user_doc.get("bio", "")}
'''

    files["backend/app/api/routes/projects.py"] = '''import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import ProjectCreate, ProjectUpdate

router = APIRouter()

@router.get("")
def list_projects(featured_only: Optional[bool] = False):
    projects = db.find_all("projects")
    if featured_only:
        projects = [p for p in projects if p.get("featured") is True]
    return projects

@router.get("/{project_id}")
def get_project(project_id: str):
    p = db.find_one("projects", "id", project_id)
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return p

@router.post("")
def create_project(payload: ProjectCreate, user: dict = Depends(get_current_user)):
    item = payload.model_dump()
    item["id"] = "proj-" + str(uuid.uuid4())[:8]
    created = db.insert("projects", item)
    return created

@router.put("/{project_id}")
def update_project(project_id: str, payload: ProjectUpdate, user: dict = Depends(get_current_user)):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    updated = db.update("projects", "id", project_id, updates)
    if not updated:
        raise HTTPException(status_code=404, detail="Project not found")
    return updated

@router.delete("/{project_id}")
def delete_project(project_id: str, user: dict = Depends(get_current_user)):
    success = db.delete("projects", "id", project_id)
    if not success:
        raise HTTPException(status_code=404, detail="Project not found")
    return {"status": "success", "message": "Project deleted"}
'''

    files["backend/app/api/routes/skills.py"] = '''import uuid
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import SkillCreate, SkillUpdate

router = APIRouter()

@router.get("")
def list_skills():
    return db.find_all("skills")

@router.post("")
def create_skill(payload: SkillCreate, user: dict = Depends(get_current_user)):
    item = payload.model_dump()
    item["id"] = "sk-" + str(uuid.uuid4())[:8]
    return db.insert("skills", item)

@router.put("/{skill_id}")
def update_skill(skill_id: str, payload: SkillUpdate, user: dict = Depends(get_current_user)):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    res = db.update("skills", "id", skill_id, updates)
    if not res:
        raise HTTPException(status_code=404, detail="Skill not found")
    return res

@router.delete("/{skill_id}")
def delete_skill(skill_id: str, user: dict = Depends(get_current_user)):
    if not db.delete("skills", "id", skill_id):
        raise HTTPException(status_code=404, detail="Skill not found")
    return {"status": "success"}
'''

    files["backend/app/api/routes/messages.py"] = '''import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import MessageCreate

router = APIRouter()

@router.post("")
def send_message(payload: MessageCreate):
    msg = payload.model_dump()
    msg["id"] = "msg-" + str(uuid.uuid4())[:8]
    msg["created_at"] = datetime.now(timezone.utc).isoformat()
    msg["read"] = False
    return db.insert("messages", msg)

@router.get("")
def list_messages(user: dict = Depends(get_current_user)):
    msgs = db.find_all("messages")
    return sorted(msgs, key=lambda m: m.get("created_at", ""), reverse=True)

@router.patch("/{message_id}/read")
def mark_as_read(message_id: str, user: dict = Depends(get_current_user)):
    res = db.update("messages", "id", message_id, {"read": True})
    if not res:
        raise HTTPException(status_code=404, detail="Message not found")
    return res

@router.delete("/{message_id}")
def delete_message(message_id: str, user: dict = Depends(get_current_user)):
    if not db.delete("messages", "id", message_id):
        raise HTTPException(status_code=404, detail="Message not found")
    return {"status": "success"}
'''

    files["backend/app/api/routes/dashboard.py"] = '''from fastapi import APIRouter, Depends
from app.core.database import db
from app.core.security import get_current_user

router = APIRouter()

@router.get("/stats")
def get_stats(user: dict = Depends(get_current_user)):
    projects = db.find_all("projects")
    skills = db.find_all("skills")
    messages = db.find_all("messages")
    unread_messages = len([m for m in messages if not m.get("read", False)])
    return {
        "total_projects": len(projects),
        "featured_projects": len([p for p in projects if p.get("featured", False)]),
        "total_skills": len(skills),
        "total_messages": len(messages),
        "unread_messages": unread_messages,
    }
'''

    files["backend/app/main.py"] = f'''from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.routes import auth, projects, skills, messages, dashboard

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projects"])
app.include_router(skills.router, prefix="/api/skills", tags=["Skills"])
app.include_router(messages.router, prefix="/api/messages", tags=["Messages"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])

@app.get("/api/health")
def health():
    return {{"status": "success", "message": f"{{settings.app_name}} backend is running"}}

_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(_DIST / "assets")), name="assets")
    @app.get("/{{full_path:path}}", include_in_schema=False)
    def serve_spa(full_path: str):
        return FileResponse(str(_DIST / "index.html"))
'''

    files["backend/tests/__init__.py"] = ""
    files["backend/tests/test_api.py"] = '''import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "success"

@pytest.mark.asyncio
async def test_public_projects_and_skills():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        p_res = await client.get("/api/projects")
        assert p_res.status_code == 200
        assert len(p_res.json()) >= 1

        s_res = await client.get("/api/skills")
        assert s_res.status_code == 200
        assert len(s_res.json()) >= 1

@pytest.mark.asyncio
async def test_contact_form_submission():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        msg = {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "subject": "Freelance Inquiry",
            "content": "Hi Alex, I have an exciting web project to discuss."
        }
        res = await client.post("/api/messages", json=msg)
        assert res.status_code == 200
        assert res.json()["email"] == "jane@example.com"
'''

    # --- FRONTEND ---
    files["frontend/package.json"] = '''{
  "name": "portfolio-frontend",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite --port 5180",
    "build": "vite build",
    "preview": "vite preview --port 5180"
  },
  "dependencies": {
    "react": "^19.0.0",
    "react-dom": "^19.0.0"
  },
  "devDependencies": {
    "@tailwindcss/vite": "^4.0.0",
    "@vitejs/plugin-react": "^4.3.0",
    "tailwindcss": "^4.0.0",
    "vite": "^6.0.0"
  }
}'''

    files["frontend/vite.config.js"] = '''import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5180,
  },
});'''

    files["frontend/index.html"] = f'''<!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{project_name}</title>
  </head>
  <body class="bg-slate-50 text-slate-900 antialiased font-sans">
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>'''

    files["frontend/src/index.css"] = '''@import "tailwindcss";
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
}
'''

    files["frontend/src/main.jsx"] = '''import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './index.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);'''

    files["frontend/src/services/api.js"] = '''const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8010/api';

function getAuthHeader() {
  const token = localStorage.getItem('token');
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function apiCall(endpoint, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...getAuthHeader(), ...options.headers };
  try {
    const res = await fetch(`${BASE_URL}${endpoint}`, { ...options, headers });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
    return { data, error: null };
  } catch (err) {
    return { data: null, error: err.message };
  }
}

export const api = {
  login: (email, password) => apiCall('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  getMe: () => apiCall('/auth/me'),
  getProjects: (featuredOnly) => apiCall(`/projects${featuredOnly ? '?featured_only=true' : ''}`),
  createProject: (data) => apiCall('/projects', { method: 'POST', body: JSON.stringify(data) }),
  deleteProject: (id) => apiCall(`/projects/${id}`, { method: 'DELETE' }),
  getSkills: () => apiCall('/skills'),
  sendMessage: (data) => apiCall('/messages', { method: 'POST', body: JSON.stringify(data) }),
  getMessages: () => apiCall('/messages'),
  markMessageRead: (id) => apiCall(`/messages/${id}/read`, { method: 'PATCH' }),
  deleteMessage: (id) => apiCall(`/messages/${id}`, { method: 'DELETE' }),
  getStats: () => apiCall('/dashboard/stats'),
};'''

    files["frontend/src/App.jsx"] = '''import { useState, useEffect } from 'react';
import { api } from './services/api';

export default function App() {
  const [view, setView] = useState('home'); // 'home' | 'admin' | 'login'
  const [user, setUser] = useState(null);
  const [projects, setProjects] = useState([]);
  const [skills, setSkills] = useState([]);
  const [messages, setMessages] = useState([]);
  const [contactForm, setContactForm] = useState({ name: '', email: '', subject: '', content: '' });
  const [contactStatus, setContactStatus] = useState(null);
  const [loginForm, setLoginForm] = useState({ email: 'admin@example.com', password: 'admin123' });
  const [loginError, setLoginError] = useState(null);

  useEffect(() => {
    async function loadPublic() {
      const [pRes, sRes] = await Promise.all([api.getProjects(), api.getSkills()]);
      if (pRes.data) setProjects(pRes.data);
      if (sRes.data) setSkills(sRes.data);
      const token = localStorage.getItem('token');
      if (token) {
        const meRes = await api.getMe();
        if (meRes.data) setUser(meRes.data);
      }
    }
    loadPublic();
  }, []);

  useEffect(() => {
    if (view === 'admin' && user) {
      api.getMessages().then((res) => {
        if (res.data) setMessages(res.data);
      });
    }
  }, [view, user]);

  async function handleSendMessage(e) {
    e.preventDefault();
    setContactStatus('Sending...');
    const res = await api.sendMessage(contactForm);
    if (res.error) {
      setContactStatus(`Error: ${res.error}`);
    } else {
      setContactStatus('Thank you! Your message has been sent successfully.');
      setContactForm({ name: '', email: '', subject: '', content: '' });
    }
  }

  async function handleLogin(e) {
    e.preventDefault();
    setLoginError(null);
    const res = await api.login(loginForm.email, loginForm.password);
    if (res.error) {
      setLoginError(res.error);
    } else {
      localStorage.setItem('token', res.data.access_token);
      setUser(res.data.user);
      setView('admin');
    }
  }

  function handleLogout() {
    localStorage.removeItem('token');
    setUser(null);
    setView('home');
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col font-sans">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <button onClick={() => setView('home')} className="flex items-center gap-2 font-bold text-slate-900 text-lg">
            <span className="w-8 h-8 rounded-lg bg-blue-600 text-white flex items-center justify-center text-sm font-bold">P</span>
            <span>Developer Portfolio</span>
          </button>
          <nav className="flex items-center gap-4 text-sm font-medium">
            <button onClick={() => setView('home')} className={`hover:text-blue-600 ${view === 'home' ? 'text-blue-600 font-bold' : 'text-slate-600'}`}>Portfolio</button>
            {user ? (
              <>
                <button onClick={() => setView('admin')} className={`hover:text-blue-600 ${view === 'admin' ? 'text-blue-600 font-bold' : 'text-slate-600'}`}>Admin Portal</button>
                <button onClick={handleLogout} className="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 text-xs font-semibold text-rose-600">Logout</button>
              </>
            ) : (
              <button onClick={() => setView('login')} className="px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold">Admin Login</button>
            )}
          </nav>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex-1">
        {view === 'home' && (
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-12 space-y-16">
            {/* Hero */}
            <section className="text-center max-w-3xl mx-auto space-y-4">
              <span className="text-xs px-3 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200 font-semibold uppercase tracking-wider">Available for New Projects</span>
              <h1 className="text-4xl sm:text-5xl font-extrabold text-slate-900 tracking-tight">Full-Stack Engineer & Software Architect</h1>
              <p className="text-base sm:text-lg text-slate-600 leading-relaxed">Designing and building production-grade web platforms, scalable microservices, and AI-powered applications with modern Python, React, and local LLM workflows.</p>
              <div className="pt-2 flex items-center justify-center gap-3">
                <a href="#contact" className="px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-sm shadow-sm transition-colors">Get in Touch</a>
                <a href="#projects" className="px-5 py-2.5 rounded-xl border border-slate-300 hover:bg-slate-100 text-slate-700 font-semibold text-sm transition-colors">View Projects</a>
              </div>
            </section>

            {/* Skills Grid */}
            <section className="space-y-6">
              <div className="text-center">
                <h2 className="text-2xl font-bold text-slate-900">Technical Expertise</h2>
                <p className="text-xs text-slate-500 mt-1">Core frameworks, cloud infrastructure, and technologies</p>
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
                {skills.map((s) => (
                  <div key={s.id} className="p-4 bg-white rounded-xl border border-slate-200 text-center shadow-xs">
                    <p className="text-sm font-bold text-slate-800">{s.name}</p>
                    <span className="text-[10px] text-slate-400 uppercase font-semibold">{s.category}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* Featured Projects */}
            <section id="projects" className="space-y-6">
              <div className="text-center">
                <h2 className="text-2xl font-bold text-slate-900">Featured Projects</h2>
                <p className="text-xs text-slate-500 mt-1">Selected software platforms and open-source applications</p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {projects.map((p) => (
                  <div key={p.id} className="bg-white rounded-xl border border-slate-200 p-6 flex flex-col justify-between shadow-xs hover:border-slate-300 transition-colors">
                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <h3 className="text-lg font-bold text-slate-900">{p.title}</h3>
                        {p.featured && <span className="text-[10px] px-2 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200 font-bold uppercase">Featured</span>}
                      </div>
                      <p className="text-xs text-slate-600 leading-relaxed mb-4">{p.description}</p>
                    </div>
                    <div>
                      <div className="flex flex-wrap gap-1.5 mb-4">
                        {p.tech_stack?.map((t, idx) => (
                          <span key={idx} className="text-[11px] px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">{t}</span>
                        ))}
                      </div>
                      <div className="flex items-center gap-3 pt-3 border-t border-slate-100 text-xs font-semibold">
                        {p.live_url && <a href={p.live_url} target="_blank" rel="noreferrer" className="text-blue-600 hover:text-blue-800">Live Demo ↗</a>}
                        {p.repo_url && <a href={p.repo_url} target="_blank" rel="noreferrer" className="text-slate-600 hover:text-slate-800">Source Code ↗</a>}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* Contact Form */}
            <section id="contact" className="max-w-xl mx-auto bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-5">
              <div className="text-center">
                <h2 className="text-2xl font-bold text-slate-900">Send a Message</h2>
                <p className="text-xs text-slate-500 mt-1">Have a project, partnership, or opportunity in mind?</p>
              </div>
              {contactStatus && <div className="p-3 bg-blue-50 border border-blue-200 text-blue-900 text-xs rounded-lg">{contactStatus}</div>}
              <form onSubmit={handleSendMessage} className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Your Name</label>
                    <input required value={contactForm.name} onChange={(e) => setContactForm({ ...contactForm, name: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600" />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-700 mb-1">Your Email</label>
                    <input required type="email" value={contactForm.email} onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600" />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Subject</label>
                  <input required value={contactForm.subject} onChange={(e) => setContactForm({ ...contactForm, subject: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600" />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 mb-1">Message</label>
                  <textarea required rows={4} value={contactForm.content} onChange={(e) => setContactForm({ ...contactForm, content: e.target.value })} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600" />
                </div>
                <button type="submit" className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold shadow-xs">Send Inbound Message</button>
              </form>
            </section>
          </div>
        )}

        {view === 'admin' && (
          <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-8">
            <div className="flex items-center justify-between border-b border-slate-200 pb-4">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">Admin Control Center</h1>
                <p className="text-xs text-slate-500 mt-1">Review contact inquiries, manage project showcase, and update skill sets.</p>
              </div>
              <span className="text-xs px-2.5 py-1 rounded-full bg-purple-50 text-purple-700 border border-purple-200 font-bold uppercase">Owner Mode</span>
            </div>

            {/* Inbound Messages */}
            <div className="bg-white rounded-xl border border-slate-200 p-6 shadow-xs space-y-4">
              <h2 className="text-base font-bold text-slate-900">Inbound Contact Messages ({messages.length})</h2>
              {messages.length === 0 ? (
                <p className="text-xs text-slate-400">No contact messages received yet.</p>
              ) : (
                <div className="divide-y divide-slate-100">
                  {messages.map((m) => (
                    <div key={m.id} className="py-3 flex items-start justify-between gap-4">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-slate-900">{m.name}</span>
                          <span className="text-xs text-slate-400">· {m.email}</span>
                          {!m.read && <span className="text-[10px] px-2 py-0.2 rounded-full bg-blue-50 text-blue-700 font-bold uppercase">New</span>}
                        </div>
                        <p className="text-xs font-semibold text-slate-700 mt-0.5">{m.subject}</p>
                        <p className="text-xs text-slate-600 mt-1">{m.content}</p>
                      </div>
                      <span className="text-[11px] text-slate-400 whitespace-nowrap">{m.created_at ? new Date(m.created_at).toLocaleDateString() : ''}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {view === 'login' && (
          <div className="max-w-md mx-auto my-20 p-8 bg-white rounded-2xl border border-slate-200 shadow-md">
            <h2 className="text-xl font-bold text-slate-900 text-center mb-1">Portfolio Admin Login</h2>
            <p className="text-xs text-slate-400 text-center mb-6">Sign in to manage projects and read messages</p>
            {loginError && <div className="p-3 bg-rose-50 border border-rose-200 text-rose-800 text-xs rounded-lg mb-4">{loginError}</div>}
            <form onSubmit={handleLogin} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Email</label>
                <input required type="email" value={loginForm.email} onChange={(e) => setLoginForm({ ...loginForm, email: e.target.value })} className="w-full px-3 py-2 border rounded-lg border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Password</label>
                <input required type="password" value={loginForm.password} onChange={(e) => setLoginForm({ ...loginForm, password: e.target.value })} className="w-full px-3 py-2 border rounded-lg border-slate-300 text-sm focus:outline-none focus:ring-2 focus:ring-blue-600" />
              </div>
              <button type="submit" className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold shadow-xs">Sign In as Admin</button>
            </form>
          </div>
        )}
      </main>

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        <p>© 2026 {''' + json.dumps(project_name) + '''}. Generated by BizForge AI.</p>
      </footer>
    </div>
  );
}'''

    return files

