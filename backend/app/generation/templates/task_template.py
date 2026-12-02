"""
Task Management & Kanban Application Template Generator.
Generates a complete, runnable Task Management / Kanban platform:
- FastAPI backend with persistent document store
- Full CRUD for tasks, status tracking, columns, priorities, assignees
- Interactive Kanban Board (To Do, In Progress, Review, Done)
- React 19 + Tailwind CSS frontend
"""
from typing import Any, Dict


def get_task_files(project_name: str = "TaskFlow Kanban", project_plan: Dict[str, Any] = None) -> Dict[str, str]:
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
        "SECRET_KEY=taskflow-pipeline-secret-key-32chars-min\n"
        "ALLOW_ORIGINS=http://localhost:5180,http://localhost:5173\n"
    )

    files["README.md"] = f"""# {project_name}

A collaborative Task Management and Kanban application built with **FastAPI**, **React 19**, and **Tailwind CSS**.

## Features

- **Kanban Board**: Drag and move tasks across To Do, In Progress, Review, and Done.
- **Task Prioritization**: Urgent, High, Medium, and Low priority tags with due date tracking.
- **Search & Filter**: Real-time task search and priority filtering.
- **Interactive Modals**: Seamless task creation, status updates, and deletion.
- **Document Store**: Built-in JSON/SQLite persistent storage.

## Quick Start

```bash
python run_app.py
```
Open **http://localhost:8010** in your browser.
"""

    files["run_app.py"] = '''"""
Convenience launcher for generated Task Management application.
"""
import sys
import subprocess
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"

def main():
    print("=" * 60)
    print("  Starting TaskFlow Kanban Application...")
    print("  Backend API:  http://localhost:8010")
    print("  Swagger Docs: http://localhost:8010/docs")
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
        "8010",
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
        "pytest==8.3.4\n"
        "pytest-asyncio==0.24.0\n"
    )
    files["backend/app/__init__.py"] = ""
    files["backend/app/core/__init__.py"] = ""
    files["backend/app/api/__init__.py"] = ""
    files["backend/app/api/routes/__init__.py"] = ""

    files["backend/app/core/config.py"] = f'''from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    app_name: str = "{project_name}"
    port: int = 8010
    host: str = "0.0.0.0"
    secret_key: str = "taskflow-secret-key-32chars-min-change"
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
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from app.core.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)

def hash_password(password: str) -> str:
    salt = "tasksalt987"
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return hash_password(plain_password) == hashed_password

def create_access_token(data: dict) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = data.copy()
    payload["exp"] = int(time.time()) + (settings.access_token_expire_minutes * 60)
    h_b64 = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    p_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    signature = hmac.new(settings.secret_key.encode(), f"{h_b64}.{p_b64}".encode(), hashlib.sha256).digest()
    s_b64 = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{h_b64}.{p_b64}.{s_b64}"

def decode_token(token: str) -> Optional[dict]:
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        h_b64, p_b64, s_b64 = parts
        rem = len(p_b64) % 4
        if rem > 0:
            p_b64 += "=" * (4 - rem)
        return json.loads(base64.urlsafe_b64decode(p_b64.encode()).decode())
    except Exception:
        return None

def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> Optional[dict]:
    if not token:
        return None
    data = decode_token(token)
    if not data or "sub" not in data:
        return None
    from app.core.database import db
    user = db.find_one("users", {"email": data["sub"]})
    return user
'''

    files["backend/app/core/database.py"] = '''import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.core.security import hash_password

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
DATA_FILE = DATA_DIR / "task_data.json"

class DocumentStore:
    def __init__(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.file_path = DATA_FILE
        self._load()

    def _load(self):
        if self.file_path.exists():
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except Exception:
                self._seed_default()
        else:
            self._seed_default()

    def _seed_default(self):
        self.data = {
            "users": [
                {
                    "id": "u-admin",
                    "email": "admin@example.com",
                    "hashed_password": hash_password("admin123"),
                    "name": "Sarah Connor",
                    "role": "Lead",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                {
                    "id": "u-member",
                    "email": "staff@example.com",
                    "hashed_password": hash_password("staff123"),
                    "name": "John Doe",
                    "role": "Developer",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            ],
            "tasks": [
                {
                    "id": "t-1",
                    "title": "Design System Architecture",
                    "description": "Outline high-level microservices, database schemas, and API contracts.",
                    "column": "Done",
                    "priority": "High",
                    "assignee": "Sarah Connor",
                    "due_date": "2026-11-20",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                {
                    "id": "t-2",
                    "title": "Implement JWT Auth & RBAC",
                    "description": "Build bearer authentication, token refresh, and permission middleware.",
                    "column": "In Progress",
                    "priority": "Urgent",
                    "assignee": "John Doe",
                    "due_date": "2026-11-15",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                {
                    "id": "t-3",
                    "title": "Frontend Responsive Kanban Board",
                    "description": "Build draggable task cards, column lane layout, and priority color badges.",
                    "column": "Review",
                    "priority": "Medium",
                    "assignee": "Sarah Connor",
                    "due_date": "2026-11-18",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                },
                {
                    "id": "t-4",
                    "title": "Automated End-to-End Test Suite",
                    "description": "Write integration test harness for task creation and workflow transitions.",
                    "column": "To Do",
                    "priority": "Low",
                    "assignee": "John Doe",
                    "due_date": "2026-11-25",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            ]
        }
        self._save()

    def _save(self):
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def find_all(self, collection: str, query: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        items = self.data.get(collection, [])
        if not query:
            return items
        res = []
        for item in items:
            match = True
            for k, v in query.items():
                if item.get(k) != v:
                    match = False
                    break
            if match:
                res.append(item)
        return res

    def find_one(self, collection: str, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        results = self.find_all(collection, query)
        return results[0] if results else None

    def insert(self, collection: str, doc: Dict[str, Any]) -> Dict[str, Any]:
        if "id" not in doc:
            doc["id"] = "t-" + str(uuid.uuid4())[:8]
        if "created_at" not in doc:
            doc["created_at"] = datetime.now(timezone.utc).isoformat()
        if collection not in self.data:
            self.data[collection] = []
        self.data[collection].append(doc)
        self._save()
        return doc

    def update(self, collection: str, doc_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        items = self.data.get(collection, [])
        for item in items:
            if item.get("id") == doc_id:
                item.update(updates)
                self._save()
                return item
        return None

    def delete(self, collection: str, doc_id: str) -> bool:
        items = self.data.get(collection, [])
        initial_len = len(items)
        self.data[collection] = [i for i in items if i.get("id") != doc_id]
        if len(self.data[collection]) < initial_len:
            self._save()
            return True
        return False

db = DocumentStore()
'''

    files["backend/app/api/routes/auth.py"] = '''from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from app.core.database import db
from app.core.security import create_access_token, verify_password, get_current_user
from fastapi import Depends

router = APIRouter()

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/login")
def login(req: LoginRequest):
    user = db.find_one("users", {"email": req.email})
    if not user or not verify_password(req.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    token = create_access_token({"sub": user["email"], "role": user["role"]})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {"id": user["id"], "email": user["email"], "name": user["name"], "role": user["role"]},
    }

@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    if not current_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return {"id": current_user["id"], "email": current_user["email"], "name": current_user["name"], "role": current_user["role"]}
'''

    files["backend/app/api/routes/tasks.py"] = '''from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from app.core.database import db

router = APIRouter()

class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    column: Optional[str] = "To Do"
    priority: Optional[str] = "Medium"
    assignee: Optional[str] = "Unassigned"
    due_date: Optional[str] = ""

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    column: Optional[str] = None
    priority: Optional[str] = None
    assignee: Optional[str] = None
    due_date: Optional[str] = None

class TaskMove(BaseModel):
    column: str

@router.get("")
def list_tasks(column: Optional[str] = None, priority: Optional[str] = None, search: Optional[str] = None):
    query = {}
    if column:
        query["column"] = column
    if priority:
        query["priority"] = priority
    tasks = db.find_all("tasks", query if query else None)
    if search:
        s = search.lower()
        tasks = [t for t in tasks if s in t.get("title", "").lower() or s in t.get("description", "").lower()]
    return tasks

@router.post("")
def create_task(task: TaskCreate):
    created = db.insert("tasks", task.model_dump())
    return created

@router.patch("/{task_id}/move")
def move_task(task_id: str, req: TaskMove):
    updated = db.update("tasks", task_id, {"column": req.column})
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return updated

@router.put("/{task_id}")
def update_task(task_id: str, updates: TaskUpdate):
    data = {k: v for k, v in updates.model_dump().items() if v is not None}
    updated = db.update("tasks", task_id, data)
    if not updated:
        raise HTTPException(status_code=404, detail="Task not found")
    return updated

@router.delete("/{task_id}")
def delete_task(task_id: str):
    success = db.delete("tasks", task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "success", "message": "Task deleted"}
'''

    files["backend/app/api/routes/dashboard.py"] = '''from fastapi import APIRouter
from app.core.database import db

router = APIRouter()

@router.get("/stats")
def get_stats():
    tasks = db.find_all("tasks")
    total = len(tasks)
    completed = len([t for t in tasks if t.get("column") == "Done"])
    in_progress = len([t for t in tasks if t.get("column") == "In Progress"])
    review = len([t for t in tasks if t.get("column") == "Review"])
    urgent = len([t for t in tasks if t.get("priority") == "Urgent"])
    
    return {
        "total_tasks": total,
        "completed": completed,
        "in_progress": in_progress,
        "review": review,
        "urgent": urgent,
        "completion_rate": round((completed / total * 100), 1) if total > 0 else 0.0,
    }
'''

    files["backend/app/main.py"] = '''from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.routes import auth, tasks, dashboard

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\\.0\\.0\\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["Tasks"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])

@app.get("/api/health")
def health():
    return {"status": "success", "message": f"{settings.app_name} backend is running"}

_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if _DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(_DIST / "assets")), name="assets")
    @app.get("/{full_path:path}", include_in_schema=False)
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
async def test_tasks_crud():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        list_res = await client.get("/api/tasks")
        assert list_res.status_code == 200
        assert len(list_res.json()) >= 1

        create_res = await client.post("/api/tasks", json={
            "title": "Unit Test Task",
            "description": "Created by automated integration test",
            "column": "To Do",
            "priority": "High"
        })
        assert create_res.status_code == 200
        task_id = create_res.json()["id"]

        move_res = await client.patch(f"/api/tasks/{task_id}/move", json={"column": "Done"})
        assert move_res.status_code == 200
        assert move_res.json()["column"] == "Done"
'''

    # --- FRONTEND ---
    files["frontend/package.json"] = '''{
  "name": "taskflow-frontend",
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
  getTasks: (params = {}) => {
    const query = new URLSearchParams(params).toString();
    return apiCall(`/tasks${query ? `?${query}` : ''}`);
  },
  createTask: (data) => apiCall('/tasks', { method: 'POST', body: JSON.stringify(data) }),
  moveTask: (id, column) => apiCall(`/tasks/${id}/move`, { method: 'PATCH', body: JSON.stringify({ column }) }),
  updateTask: (id, data) => apiCall(`/tasks/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteTask: (id) => apiCall(`/tasks/${id}`, { method: 'DELETE' }),
  getStats: () => apiCall('/dashboard/stats'),
};'''

    files["frontend/src/App.jsx"] = f'''import {{ useState, useEffect }} from 'react';
import {{ api }} from './services/api';

const COLUMNS = ['To Do', 'In Progress', 'Review', 'Done'];
const PRIORITIES = ['All', 'Urgent', 'High', 'Medium', 'Low'];

export default function App() {{
  const [tasks, setTasks] = useState([]);
  const [stats, setStats] = useState(null);
  const [filterPriority, setFilterPriority] = useState('All');
  const [search, setSearch] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [newTask, setNewTask] = useState({{
    title: '',
    description: '',
    column: 'To Do',
    priority: 'Medium',
    assignee: 'Sarah Connor',
    due_date: '',
  }});

  const loadData = async () => {{
    const [tRes, sRes] = await Promise.all([
      api.getTasks({{ search, ...(filterPriority !== 'All' ? {{ priority: filterPriority }} : {{}}) }}),
      api.getStats(),
    ]);
    if (tRes.data) setTasks(tRes.data);
    if (sRes.data) setStats(sRes.data);
  }};

  useEffect(() => {{
    loadData();
  }}, [filterPriority, search]);

  const handleCreate = async (e) => {{
    e.preventDefault();
    if (!newTask.title.trim()) return;
    await api.createTask(newTask);
    setShowModal(false);
    setNewTask({{ title: '', description: '', column: 'To Do', priority: 'Medium', assignee: 'Sarah Connor', due_date: '' }});
    loadData();
  }};

  const handleMove = async (taskId, targetCol) => {{
    await api.moveTask(taskId, targetCol);
    loadData();
  }};

  const handleDelete = async (taskId) => {{
    if (!confirm('Delete this task?')) return;
    await api.deleteTask(taskId);
    loadData();
  }};

  const priorityColor = (p) => {{
    switch (p) {{
      case 'Urgent': return 'bg-rose-100 text-rose-700 border-rose-200';
      case 'High': return 'bg-amber-100 text-amber-700 border-amber-200';
      case 'Medium': return 'bg-blue-100 text-blue-700 border-blue-200';
      case 'Low': return 'bg-slate-100 text-slate-700 border-slate-200';
      default: return 'bg-slate-100 text-slate-700 border-slate-200';
    }}
  }};

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans">
      {{/* Header */}}
      <header className="sticky top-0 z-30 bg-white border-b border-slate-200 shadow-2xs">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="w-9 h-9 rounded-xl bg-indigo-600 text-white font-bold flex items-center justify-center text-sm shadow-xs">
              TF
            </span>
            <div>
              <h1 className="text-base font-bold text-slate-900 leading-tight">{project_name}</h1>
              <p className="text-[11px] text-slate-500">Agile Team Kanban Board</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <input
              type="text"
              placeholder="Search tasks..."
              value={{search}}
              onChange={{(e) => setSearch(e.target.value)}}
              className="px-3 py-1.5 text-xs bg-slate-100 border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-600 w-44 sm:w-60"
            />
            <button
              onClick={{() => setShowModal(true)}}
              className="px-3.5 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-lg text-xs flex items-center gap-1.5 shadow-xs transition-colors"
            >
              <span>+ Add Task</span>
            </button>
          </div>
        </div>
      </header>

      {{/* Main */}}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 space-y-6">
        {{/* Stats & Filter Bar */}}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-4 bg-white rounded-xl border border-slate-200 shadow-2xs">
            <p className="text-[11px] text-slate-500 font-medium">Total Tasks</p>
            <p className="text-2xl font-bold text-slate-900 mt-0.5">{{stats?.total_tasks || 0}}</p>
          </div>
          <div className="p-4 bg-white rounded-xl border border-slate-200 shadow-2xs">
            <p className="text-[11px] text-slate-500 font-medium">In Progress</p>
            <p className="text-2xl font-bold text-blue-600 mt-0.5">{{stats?.in_progress || 0}}</p>
          </div>
          <div className="p-4 bg-white rounded-xl border border-slate-200 shadow-2xs">
            <p className="text-[11px] text-slate-500 font-medium">Urgent Backlog</p>
            <p className="text-2xl font-bold text-rose-600 mt-0.5">{{stats?.urgent || 0}}</p>
          </div>
          <div className="p-4 bg-white rounded-xl border border-slate-200 shadow-2xs">
            <p className="text-[11px] text-slate-500 font-medium">Completed</p>
            <p className="text-2xl font-bold text-emerald-600 mt-0.5">{{stats?.completed || 0}}</p>
          </div>
        </div>

        {{/* Filter Chips */}}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 text-xs">
          <span className="font-semibold text-slate-600 mr-1">Priority:</span>
          {{PRIORITIES.map((p) => (
            <button
              key={{p}}
              onClick={{() => setFilterPriority(p)}}
              className={{`px-3 py-1 rounded-full font-medium transition-colors ${{
                filterPriority === p
                  ? 'bg-indigo-600 text-white shadow-2xs'
                  : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-100'
              }}`}}
            >
              {{p}}
            </button>
          ))}}
        </div>

        {{/* Kanban Board Columns */}}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-start">
          {{COLUMNS.map((col) => {{
            const colTasks = tasks.filter((t) => t.column === col);
            return (
              <div key={{col}} className="bg-slate-100/70 rounded-xl p-3 border border-slate-200 flex flex-col min-h-[450px]">
                <div className="flex items-center justify-between pb-2.5 mb-2 border-b border-slate-200">
                  <div className="flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-indigo-600" />
                    <h3 className="font-bold text-slate-800 text-xs uppercase tracking-wider">{{col}}</h3>
                  </div>
                  <span className="text-[11px] px-2 py-0.5 bg-white rounded-full font-bold text-slate-600 border border-slate-200">
                    {{colTasks.length}}
                  </span>
                </div>

                <div className="flex-1 space-y-3">
                  {{colTasks.map((t) => (
                    <div key={{t.id}} className="bg-white p-3.5 rounded-lg border border-slate-200 shadow-2xs hover:border-indigo-300 transition-all space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <span className={{`text-[10px] px-2 py-0.5 rounded font-bold uppercase border ${{priorityColor(t.priority)}}`}}>
                          {{t.priority}}
                        </span>
                        <button
                          onClick={{() => handleDelete(t.id)}}
                          className="text-slate-400 hover:text-rose-600 text-xs font-bold"
                          title="Delete Task"
                        >
                          ✕
                        </button>
                      </div>

                      <h4 className="font-bold text-slate-900 text-xs leading-snug">{{t.title}}</h4>
                      {{t.description && <p className="text-[11px] text-slate-600 line-clamp-2 leading-relaxed">{{t.description}}</p>}}

                      <div className="pt-2 border-t border-slate-100 flex items-center justify-between text-[11px] text-slate-500">
                        <span>👤 {{t.assignee || 'Unassigned'}}</span>
                        {{t.due_date && <span className="font-mono text-[10px]">📅 {{t.due_date}}</span>}}
                      </div>

                      {{/* Quick Lane Switcher */}}
                      <div className="pt-1 flex items-center gap-1 justify-end">
                        {{COLUMNS.filter((c) => c !== col).map((target) => (
                          <button
                            key={{target}}
                            onClick={{() => handleMove(t.id, target)}}
                            className="text-[10px] px-1.5 py-0.5 rounded bg-slate-50 hover:bg-indigo-50 hover:text-indigo-700 border border-slate-200 text-slate-600"
                            title={{`Move to ${{target}}`}}
                          >
                            → {{target}}
                          </button>
                        ))}}
                      </div>
                    </div>
                  ))}}
                  {{colTasks.length === 0 && (
                    <div className="text-center py-8 text-xs text-slate-400 italic">No tasks in this lane</div>
                  )}}
                </div>
              </div>
            );
          }})}}
        </div>
      </main>

      {{/* Create Task Modal */}}
      {{showModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 backdrop-blur-xs flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-lg space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100">
              <h3 className="font-bold text-slate-900 text-sm">Create New Task</h3>
              <button onClick={{() => setShowModal(false)}} className="text-slate-400 hover:text-slate-600 font-bold text-sm">✕</button>
            </div>

            <form onSubmit={{handleCreate}} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Task Title *</label>
                <input
                  required
                  value={{newTask.title}}
                  onChange={{(e) => setNewTask({{ ...newTask, title: e.target.value }})}}
                  placeholder="e.g. Implement payment gateway"
                  className="w-full px-3 py-2 border rounded-lg text-xs border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-600"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 mb-1">Description</label>
                <textarea
                  rows={{3}}
                  value={{newTask.description}}
                  onChange={{(e) => setNewTask({{ ...newTask, description: e.target.value }})}}
                  placeholder="Details, acceptance criteria..."
                  className="w-full px-3 py-2 border rounded-lg text-xs border-slate-300 focus:outline-none focus:ring-2 focus:ring-indigo-600"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Lane</label>
                  <select
                    value={{newTask.column}}
                    onChange={{(e) => setNewTask({{ ...newTask, column: e.target.value }})}}
                    className="w-full px-3 py-2 border rounded-lg text-xs border-slate-300 bg-white"
                  >
                    {{COLUMNS.map((c) => <option key={{c}} value={{c}}>{{c}}</option>)}}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Priority</label>
                  <select
                    value={{newTask.priority}}
                    onChange={{(e) => setNewTask({{ ...newTask, priority: e.target.value }})}}
                    className="w-full px-3 py-2 border rounded-lg text-xs border-slate-300 bg-white"
                  >
                    <option value="Urgent">Urgent</option>
                    <option value="High">High</option>
                    <option value="Medium">Medium</option>
                    <option value="Low">Low</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Assignee</label>
                  <input
                    value={{newTask.assignee}}
                    onChange={{(e) => setNewTask({{ ...newTask, assignee: e.target.value }})}}
                    className="w-full px-3 py-2 border rounded-lg text-xs border-slate-300"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-slate-700 mb-1">Due Date</label>
                  <input
                    type="date"
                    value={{newTask.due_date}}
                    onChange={{(e) => setNewTask({{ ...newTask, due_date: e.target.value }})}}
                    className="w-full px-3 py-2 border rounded-lg text-xs border-slate-300"
                  />
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={{() => setShowModal(false)}}
                  className="px-3.5 py-1.5 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50 font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-semibold shadow-xs"
                >
                  Create Task
                </button>
              </div>
            </form>
          </div>
        </div>
      )}}
    </div>
  );
}}'''

    return files
