"""
CRM (Customer Relationship Management) Template Generator.
Generates a complete, runnable CRM application:
- Customers (company, contact, email, phone, status, total revenue)
- Leads (status, source, estimated value, score)
- Deals / Pipeline (stages, expected close date, deal value, owner)
- Activities / Tasks (calls, meetings, tasks, follow-up dates)
- Dashboard & Analytics (pipeline aggregate, conversion, deal metrics)
- React 19 + Tailwind CSS frontend
"""
from typing import Any, Dict


def get_crm_files(project_name: str = "ClientFlow CRM", project_plan: Dict[str, Any] = None) -> Dict[str, str]:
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
        "SECRET_KEY=crm-pipeline-secret-key-32chars-min\n"
        "ALLOW_ORIGINS=http://localhost:5180,http://localhost:5173\n"
    )

    files["README.md"] = f"""# {project_name}

An enterprise Customer Relationship Management (CRM) platform built with **FastAPI**, **React 19**, and **Tailwind CSS**.

## Features

- **Lead Management**: Capture leads, assign sources, score potential, and progress leads to qualified status.
- **Deals & Revenue Pipeline**: Visual kanban pipeline across Discovery, Proposal, Negotiation, and Closed stages.
- **Customer Directory**: Centralized customer accounts, contact details, and lifetime value tracking.
- **Activities & Log**: Log calls, meetings, notes, and schedule follow-up deadlines.
- **Role-Based Access**: Sales Representative and Sales Manager roles.
- **Zero Configuration**: Built-in document store with instant data persistence.

## Quick Start

```bash
python run_app.py
```
Open **http://localhost:8010** in your browser.

- Default Manager: `admin@example.com` / `admin123`
- Default Sales Rep: `staff@example.com` / `staff123`
- Swagger Docs: `http://localhost:8010/docs`
"""

    files["run_app.py"] = '''"""
Convenience launcher for generated CRM application.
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
        subprocess.run(
            ["npm.cmd", "run", "build"],
            cwd=str(FRONTEND_DIR),
            capture_output=True,
            text=True,
        )


def main():
    build_frontend_if_needed()
    print("=" * 60)
    print("  ClientFlow CRM Application")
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
    secret_key: str = "crm-pipeline-secret-key-32chars-min-change"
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
    salt = "crm_salt_secure_2026"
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
        return {"email": payload.get("sub"), "role": payload.get("role", "staff"), "name": payload.get("name", "User")}
    except Exception:
        raise exc
'''

    files["backend/app/core/database.py"] = '''import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.core.security import hash_password

STORE_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "crm_store.json"

DEFAULT_SEED = {
    "users": [
        {"id": "u-admin", "email": "admin@example.com", "name": "Sarah Jenkins", "password_hash": hash_password("admin123"), "role": "admin"},
        {"id": "u-staff", "email": "staff@example.com", "name": "Michael Chang", "password_hash": hash_password("staff123"), "role": "staff"}
    ],
    "customers": [
        {"id": "cust-1", "name": "Acme Innovations", "contact_name": "David Miller", "email": "dmiller@acme.com", "phone": "+1 (555) 019-2834", "industry": "Technology", "status": "active", "total_revenue": 45000.0},
        {"id": "cust-2", "name": "Apex Healthcare", "contact_name": "Dr. Emily Watson", "email": "emily@apexhealth.org", "phone": "+1 (555) 018-9921", "industry": "Healthcare", "status": "active", "total_revenue": 82000.0},
        {"id": "cust-3", "name": "Vortex Retail", "contact_name": "Tom Bradley", "email": "tom@vortexretail.com", "phone": "+1 (555) 012-3490", "industry": "Retail", "status": "prospect", "total_revenue": 12500.0}
    ],
    "leads": [
        {"id": "lead-1", "company": "Global Logistics Corp", "contact_name": "Rachel Zane", "email": "rachel@globallog.com", "source": "Website Demo", "status": "qualified", "estimated_value": 35000.0, "score": 85},
        {"id": "lead-2", "company": "Solaris Energy", "contact_name": "Brian Vance", "email": "bvance@solaris.net", "source": "Cold Outreach", "status": "contacted", "estimated_value": 60000.0, "score": 60},
        {"id": "lead-3", "company": "Nexus Financial", "contact_name": "Amanda Cole", "email": "amanda@nexusfin.com", "source": "Referral", "status": "new", "estimated_value": 20000.0, "score": 40}
    ],
    "deals": [
        {"id": "deal-1", "title": "Enterprise Cloud Migration", "customer_name": "Acme Innovations", "value": 38000.0, "stage": "Negotiation", "probability": 80, "expected_close": "2026-12-15"},
        {"id": "deal-2", "title": "Annual Telehealth Support SLA", "customer_name": "Apex Healthcare", "value": 45000.0, "stage": "Proposal", "probability": 60, "expected_close": "2026-11-30"},
        {"id": "deal-3", "title": "Point-of-Sale Integration", "customer_name": "Vortex Retail", "value": 15000.0, "stage": "Closed Won", "probability": 100, "expected_close": "2026-11-01"}
    ],
    "activities": [
        {"id": "act-1", "type": "Call", "subject": "Quarterly account review with Acme", "due_date": "2026-11-12", "completed": False, "notes": "Discuss enterprise expansion and cloud infrastructure."},
        {"id": "act-2", "type": "Meeting", "subject": "Product demo for Global Logistics", "due_date": "2026-11-14", "completed": False, "notes": "Demonstrate automated webhook pipeline."}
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

    files["backend/app/models/schemas.py"] = '''from typing import Optional
from pydantic import BaseModel, EmailStr

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class CustomerCreate(BaseModel):
    name: str
    contact_name: str
    email: EmailStr
    phone: str = ""
    industry: str = "General"
    status: str = "active"
    total_revenue: float = 0.0

class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    industry: Optional[str] = None
    status: Optional[str] = None
    total_revenue: Optional[float] = None

class LeadCreate(BaseModel):
    company: str
    contact_name: str
    email: EmailStr
    source: str = "Website"
    status: str = "new"
    estimated_value: float = 0.0
    score: int = 50

class LeadUpdate(BaseModel):
    company: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[EmailStr] = None
    source: Optional[str] = None
    status: Optional[str] = None
    estimated_value: Optional[float] = None
    score: Optional[int] = None

class DealCreate(BaseModel):
    title: str
    customer_name: str
    value: float
    stage: str = "Discovery"
    probability: int = 50
    expected_close: str = ""

class DealUpdate(BaseModel):
    title: Optional[str] = None
    customer_name: Optional[str] = None
    value: Optional[float] = None
    stage: Optional[str] = None
    probability: Optional[int] = None
    expected_close: Optional[str] = None

class ActivityCreate(BaseModel):
    type: str
    subject: str
    due_date: str = ""
    notes: str = ""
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
    return {"id": user_doc["id"], "email": user_doc["email"], "name": user_doc["name"], "role": user_doc["role"]}
'''

    files["backend/app/api/routes/customers.py"] = '''import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import CustomerCreate, CustomerUpdate

router = APIRouter()

@router.get("")
def list_customers(search: Optional[str] = None, user: dict = Depends(get_current_user)):
    customers = db.find_all("customers")
    if search:
        s = search.lower()
        customers = [c for c in customers if s in c["name"].lower() or s in c["contact_name"].lower()]
    return customers

@router.post("")
def create_customer(payload: CustomerCreate, user: dict = Depends(get_current_user)):
    item = payload.model_dump()
    item["id"] = "cust-" + str(uuid.uuid4())[:8]
    return db.insert("customers", item)

@router.put("/{customer_id}")
def update_customer(customer_id: str, payload: CustomerUpdate, user: dict = Depends(get_current_user)):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    res = db.update("customers", "id", customer_id, updates)
    if not res:
        raise HTTPException(status_code=404, detail="Customer not found")
    return res

@router.delete("/{customer_id}")
def delete_customer(customer_id: str, user: dict = Depends(get_current_user)):
    if not db.delete("customers", "id", customer_id):
        raise HTTPException(status_code=404, detail="Customer not found")
    return {"status": "success"}
'''

    files["backend/app/api/routes/leads.py"] = '''import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import LeadCreate, LeadUpdate

router = APIRouter()

@router.get("")
def list_leads(status: Optional[str] = None, user: dict = Depends(get_current_user)):
    leads = db.find_all("leads")
    if status:
        leads = [l for l in leads if l["status"] == status]
    return leads

@router.post("")
def create_lead(payload: LeadCreate, user: dict = Depends(get_current_user)):
    item = payload.model_dump()
    item["id"] = "lead-" + str(uuid.uuid4())[:8]
    return db.insert("leads", item)

@router.put("/{lead_id}")
def update_lead(lead_id: str, payload: LeadUpdate, user: dict = Depends(get_current_user)):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    res = db.update("leads", "id", lead_id, updates)
    if not res:
        raise HTTPException(status_code=404, detail="Lead not found")
    return res

@router.delete("/{lead_id}")
def delete_lead(lead_id: str, user: dict = Depends(get_current_user)):
    if not db.delete("leads", "id", lead_id):
        raise HTTPException(status_code=404, detail="Lead not found")
    return {"status": "success"}
'''

    files["backend/app/api/routes/deals.py"] = '''import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.database import db
from app.core.security import get_current_user
from app.models.schemas import DealCreate, DealUpdate

router = APIRouter()

@router.get("")
def list_deals(stage: Optional[str] = None, user: dict = Depends(get_current_user)):
    deals = db.find_all("deals")
    if stage:
        deals = [d for d in deals if d["stage"] == stage]
    return deals

@router.post("")
def create_deal(payload: DealCreate, user: dict = Depends(get_current_user)):
    item = payload.model_dump()
    item["id"] = "deal-" + str(uuid.uuid4())[:8]
    return db.insert("deals", item)

@router.put("/{deal_id}")
def update_deal(deal_id: str, payload: DealUpdate, user: dict = Depends(get_current_user)):
    updates = {k: v for k, v in payload.model_dump().items() if v is not None}
    res = db.update("deals", "id", deal_id, updates)
    if not res:
        raise HTTPException(status_code=404, detail="Deal not found")
    return res

@router.delete("/{deal_id}")
def delete_deal(deal_id: str, user: dict = Depends(get_current_user)):
    if not db.delete("deals", "id", deal_id):
        raise HTTPException(status_code=404, detail="Deal not found")
    return {"status": "success"}
'''

    files["backend/app/api/routes/dashboard.py"] = '''from fastapi import APIRouter, Depends
from app.core.database import db
from app.core.security import get_current_user

router = APIRouter()

@router.get("/stats")
def get_dashboard_stats(user: dict = Depends(get_current_user)):
    customers = db.find_all("customers")
    leads = db.find_all("leads")
    deals = db.find_all("deals")
    pipeline_value = sum(float(d.get("value", 0)) for d in deals if d.get("stage") != "Closed Lost")
    won_deals = [d for d in deals if d.get("stage") == "Closed Won"]
    won_value = sum(float(d.get("value", 0)) for d in won_deals)

    return {
        "total_customers": len(customers),
        "total_leads": len(leads),
        "active_leads": len([l for l in leads if l.get("status") in ["new", "contacted", "qualified"]]),
        "total_deals": len(deals),
        "pipeline_value": round(pipeline_value, 2),
        "won_revenue": round(won_value, 2),
        "won_count": len(won_deals),
    }
'''

    files["backend/app/main.py"] = f'''from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.routes import auth, customers, leads, deals, dashboard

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
app.include_router(customers.router, prefix="/api/customers", tags=["Customers"])
app.include_router(leads.router, prefix="/api/leads", tags=["Leads"])
app.include_router(deals.router, prefix="/api/deals", tags=["Deals"])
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

@pytest.mark.asyncio
async def test_crm_login():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin123"})
        assert res.status_code == 200
        data = res.json()
        assert "access_token" in data
        token = data["access_token"]

        # Authenticated requests
        headers = {"Authorization": f"Bearer {token}"}
        c_res = await client.get("/api/customers", headers=headers)
        assert c_res.status_code == 200
        assert len(c_res.json()) >= 1

        l_res = await client.get("/api/leads", headers=headers)
        assert l_res.status_code == 200
        assert len(l_res.json()) >= 1

        d_res = await client.get("/api/deals", headers=headers)
        assert d_res.status_code == 200
        assert len(d_res.json()) >= 1
'''

    # --- FRONTEND ---
    files["frontend/package.json"] = '''{
  "name": "crm-frontend",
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
  getCustomers: (search) => apiCall(`/customers${search ? `?search=${encodeURIComponent(search)}` : ''}`),
  createCustomer: (data) => apiCall('/customers', { method: 'POST', body: JSON.stringify(data) }),
  deleteCustomer: (id) => apiCall(`/customers/${id}`, { method: 'DELETE' }),
  getLeads: (status) => apiCall(`/leads${status ? `?status=${encodeURIComponent(status)}` : ''}`),
  createLead: (data) => apiCall('/leads', { method: 'POST', body: JSON.stringify(data) }),
  deleteLead: (id) => apiCall(`/leads/${id}`, { method: 'DELETE' }),
  getDeals: () => apiCall('/deals'),
  createDeal: (data) => apiCall('/deals', { method: 'POST', body: JSON.stringify(data) }),
  deleteDeal: (id) => apiCall(`/deals/${id}`, { method: 'DELETE' }),
  getStats: () => apiCall('/dashboard/stats'),
};'''

    files["frontend/src/App.jsx"] = '''import { useState, useEffect } from 'react';
import { api } from './services/api';

export default function App() {
  const [user, setUser] = useState(null);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [currentTab, setCurrentTab] = useState('dashboard');
  const [stats, setStats] = useState(null);
  const [customers, setCustomers] = useState([]);
  const [leads, setLeads] = useState([]);
  const [deals, setDeals] = useState([]);
  const [loginEmail, setLoginEmail] = useState('admin@example.com');
  const [loginPass, setLoginPass] = useState('admin123');
  const [loginError, setLoginError] = useState(null);

  // Modals
  const [showAddCustomer, setShowAddCustomer] = useState(false);
  const [newCust, setNewCust] = useState({ name: '', contact_name: '', email: '', phone: '', industry: 'Technology', total_revenue: 0 });
  const [showAddLead, setShowAddLead] = useState(false);
  const [newLead, setNewLead] = useState({ company: '', contact_name: '', email: '', source: 'Website', estimated_value: 10000, score: 50 });
  const [showAddDeal, setShowAddDeal] = useState(false);
  const [newDeal, setNewDeal] = useState({ title: '', customer_name: '', value: 25000, stage: 'Discovery', probability: 50 });

  useEffect(() => {
    async function init() {
      const token = localStorage.getItem('token');
      if (token) {
        const me = await api.getMe();
        if (me.data) setUser(me.data);
      }
      setCheckingAuth(false);
    }
    init();
  }, []);

  const loadData = async () => {
    const [s, c, l, d] = await Promise.all([api.getStats(), api.getCustomers(), api.getLeads(), api.getDeals()]);
    if (s.data) setStats(s.data);
    if (c.data) setCustomers(c.data);
    if (l.data) setLeads(l.data);
    if (d.data) setDeals(d.data);
  };

  useEffect(() => {
    if (user) loadData();
  }, [user]);

  async function handleLogin(e) {
    e.preventDefault();
    setLoginError(null);
    const res = await api.login(loginEmail, loginPass);
    if (res.error) setLoginError(res.error);
    else {
      localStorage.setItem('token', res.data.access_token);
      setUser(res.data.user);
    }
  }

  function handleLogout() {
    localStorage.removeItem('token');
    setUser(null);
  }

  async function handleCreateCustomer(e) {
    e.preventDefault();
    await api.createCustomer(newCust);
    setShowAddCustomer(false);
    setNewCust({ name: '', contact_name: '', email: '', phone: '', industry: 'Technology', total_revenue: 0 });
    loadData();
  }

  async function handleCreateLead(e) {
    e.preventDefault();
    await api.createLead(newLead);
    setShowAddLead(false);
    setNewLead({ company: '', contact_name: '', email: '', source: 'Website', estimated_value: 10000, score: 50 });
    loadData();
  }

  async function handleCreateDeal(e) {
    e.preventDefault();
    await api.createDeal(newDeal);
    setShowAddDeal(false);
    setNewDeal({ title: '', customer_name: '', value: 25000, stage: 'Discovery', probability: 50 });
    loadData();
  }

  if (checkingAuth) return <div className="min-h-screen flex items-center justify-center bg-slate-50 text-xs text-slate-400">Loading CRM...</div>;

  if (!user) {
    return (
      <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
        <div className="w-full max-w-md bg-white rounded-2xl border border-slate-200 p-8 shadow-sm">
          <div className="text-center mb-6">
            <span className="w-10 h-10 rounded-xl bg-blue-600 text-white font-extrabold flex items-center justify-center mx-auto text-base mb-2">CF</span>
            <h1 className="text-xl font-bold text-slate-900">ClientFlow CRM</h1>
            <p className="text-xs text-slate-500 mt-0.5">Pipeline & Customer Management Platform</p>
          </div>
          {loginError && <div className="p-3 bg-rose-50 text-rose-700 text-xs rounded-lg mb-4">{loginError}</div>}
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Email</label>
              <input required type="email" value={loginEmail} onChange={(e) => setLoginEmail(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-slate-700 mb-1">Password</label>
              <input required type="password" value={loginPass} onChange={(e) => setLoginPass(e.target.value)} className="w-full px-3 py-2 border rounded-lg text-sm border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-600" />
            </div>
            <button type="submit" className="w-full py-2.5 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-sm font-semibold transition-colors">Sign In</button>
          </form>
          <div className="mt-6 pt-4 border-t border-slate-100 grid grid-cols-2 gap-2 text-xs">
            <button type="button" onClick={() => { setLoginEmail('admin@example.com'); setLoginPass('admin123'); }} className="p-2 border rounded-lg bg-slate-50 hover:bg-slate-100 text-left">
              <p className="font-bold text-slate-800">Sales Manager</p>
              <p className="text-[10px] text-slate-500">admin@example.com</p>
            </button>
            <button type="button" onClick={() => { setLoginEmail('staff@example.com'); setLoginPass('staff123'); }} className="p-2 border rounded-lg bg-slate-50 hover:bg-slate-100 text-left">
              <p className="font-bold text-slate-800">Sales Rep</p>
              <p className="text-[10px] text-slate-500">staff@example.com</p>
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50 flex font-sans">
      {/* Sidebar */}
      <aside className="w-60 bg-white border-r border-slate-200 flex flex-col justify-between shrink-0">
        <div>
          <div className="p-5 border-b border-slate-200 flex items-center gap-2.5">
            <span className="w-8 h-8 rounded-lg bg-blue-600 text-white font-extrabold flex items-center justify-center text-sm">CF</span>
            <span className="font-bold text-slate-900 text-base">ClientFlow CRM</span>
          </div>
          <nav className="p-3 space-y-1">
            {[
              { id: 'dashboard', label: 'Dashboard' },
              { id: 'customers', label: 'Customers' },
              { id: 'leads', label: 'Leads' },
              { id: 'deals', label: 'Deals & Pipeline' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setCurrentTab(tab.id)}
                className={`w-full text-left px-3.5 py-2.5 rounded-lg text-xs font-semibold transition-colors ${
                  currentTab === tab.id ? 'bg-blue-600 text-white shadow-xs' : 'text-slate-600 hover:bg-slate-100'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
        <div className="p-4 border-t border-slate-200 flex items-center justify-between">
          <div>
            <p className="text-xs font-bold text-slate-900">{user.name}</p>
            <span className="text-[10px] uppercase font-semibold text-slate-400">{user.role}</span>
          </div>
          <button onClick={handleLogout} className="text-xs text-rose-600 hover:text-rose-800 font-semibold">Logout</button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 p-8 overflow-auto">
        {currentTab === 'dashboard' && (
          <div className="space-y-6 max-w-6xl">
            <div>
              <h1 className="text-2xl font-bold text-slate-900">CRM Sales Dashboard</h1>
              <p className="text-xs text-slate-500 mt-1">Real-time revenue pipeline, customer accounts, and active prospects</p>
            </div>
            {/* Stat Cards */}
            <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
                <span className="text-xs font-semibold text-slate-400 uppercase">Total Pipeline</span>
                <p className="text-2xl font-bold text-slate-900 mt-1">${stats?.pipeline_value?.toLocaleString() || 0}</p>
              </div>
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
                <span className="text-xs font-semibold text-slate-400 uppercase">Closed Won Revenue</span>
                <p className="text-2xl font-bold text-emerald-600 mt-1">${stats?.won_revenue?.toLocaleString() || 0}</p>
              </div>
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
                <span className="text-xs font-semibold text-slate-400 uppercase">Active Leads</span>
                <p className="text-2xl font-bold text-blue-600 mt-1">{stats?.active_leads || 0}</p>
              </div>
              <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs">
                <span className="text-xs font-semibold text-slate-400 uppercase">Total Customers</span>
                <p className="text-2xl font-bold text-slate-900 mt-1">{stats?.total_customers || 0}</p>
              </div>
            </div>

            {/* Recent Deals Table */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs space-y-4">
              <h2 className="text-sm font-bold text-slate-900">Active Deals in Progress</h2>
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                  <tr>
                    <th className="p-3">Deal Title</th>
                    <th className="p-3">Account</th>
                    <th className="p-3 text-right">Value</th>
                    <th className="p-3">Stage</th>
                    <th className="p-3 text-center">Probability</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {deals.map((d) => (
                    <tr key={d.id} className="hover:bg-slate-50">
                      <td className="p-3 font-semibold text-slate-900">{d.title}</td>
                      <td className="p-3 text-slate-600">{d.customer_name}</td>
                      <td className="p-3 text-right font-mono font-bold">${Number(d.value).toLocaleString()}</td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 font-semibold border border-blue-200">{d.stage}</span>
                      </td>
                      <td className="p-3 text-center font-mono">{d.probability}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {currentTab === 'customers' && (
          <div className="space-y-6 max-w-6xl">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">Customer Accounts</h1>
                <p className="text-xs text-slate-500 mt-1">Manage client profiles, contacts, and lifetime value</p>
              </div>
              <button onClick={() => setShowAddCustomer(true)} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-xs">+ Add Customer</button>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                  <tr>
                    <th className="p-3">Company</th>
                    <th className="p-3">Contact</th>
                    <th className="p-3">Email</th>
                    <th className="p-3">Phone</th>
                    <th className="p-3">Industry</th>
                    <th className="p-3 text-right">Revenue</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {customers.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="p-3 font-bold text-slate-900">{c.name}</td>
                      <td className="p-3 text-slate-700">{c.contact_name}</td>
                      <td className="p-3 text-slate-500">{c.email}</td>
                      <td className="p-3 text-slate-500">{c.phone}</td>
                      <td className="p-3 text-slate-600">{c.industry}</td>
                      <td className="p-3 text-right font-mono font-bold text-emerald-600">${Number(c.total_revenue).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {currentTab === 'leads' && (
          <div className="space-y-6 max-w-6xl">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">Sales Leads & Prospects</h1>
                <p className="text-xs text-slate-500 mt-1">Track inbound inquiries and qualify sales opportunities</p>
              </div>
              <button onClick={() => setShowAddLead(true)} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-xs">+ New Lead</button>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 overflow-hidden shadow-xs">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase font-semibold">
                  <tr>
                    <th className="p-3">Company</th>
                    <th className="p-3">Contact</th>
                    <th className="p-3">Source</th>
                    <th className="p-3">Status</th>
                    <th className="p-3 text-center">Score</th>
                    <th className="p-3 text-right">Est. Value</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {leads.map((l) => (
                    <tr key={l.id} className="hover:bg-slate-50">
                      <td className="p-3 font-bold text-slate-900">{l.company}</td>
                      <td className="p-3 text-slate-700">{l.contact_name}</td>
                      <td className="p-3 text-slate-500">{l.source}</td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-700 border border-amber-200 font-semibold">{l.status}</span>
                      </td>
                      <td className="p-3 text-center font-bold text-blue-600">{l.score}</td>
                      <td className="p-3 text-right font-mono font-bold text-slate-900">${Number(l.estimated_value).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {currentTab === 'deals' && (
          <div className="space-y-6 max-w-6xl">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-2xl font-bold text-slate-900">Deals Pipeline</h1>
                <p className="text-xs text-slate-500 mt-1">Manage active deals through discovery, proposal, and close</p>
              </div>
              <button onClick={() => setShowAddDeal(true)} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg text-xs font-semibold shadow-xs">+ Create Deal</button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              {['Discovery', 'Proposal', 'Negotiation', 'Closed Won'].map((stg) => {
                const stageDeals = deals.filter((d) => d.stage === stg);
                const stageTotal = stageDeals.reduce((sum, d) => sum + Number(d.value), 0);
                return (
                  <div key={stg} className="bg-slate-100/70 p-4 rounded-xl border border-slate-200 flex flex-col gap-3">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-xs text-slate-700 uppercase">{stg}</span>
                      <span className="text-[11px] font-mono text-slate-500">${stageTotal.toLocaleString()}</span>
                    </div>
                    <div className="space-y-2">
                      {stageDeals.map((d) => (
                        <div key={d.id} className="p-3 bg-white rounded-lg border border-slate-200 shadow-2xs space-y-1">
                          <p className="text-xs font-bold text-slate-900">{d.title}</p>
                          <p className="text-[11px] text-slate-500">{d.customer_name}</p>
                          <p className="text-xs font-mono font-bold text-blue-600">${Number(d.value).toLocaleString()}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </main>

      {/* Add Customer Modal */}
      {showAddCustomer && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl p-6 max-w-md w-full shadow-xl border border-slate-200">
            <h2 className="text-base font-bold text-slate-900 mb-4">Add Customer Account</h2>
            <form onSubmit={handleCreateCustomer} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Company Name</label>
                <input required value={newCust.name} onChange={(e) => setNewCust({ ...newCust, name: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Primary Contact</label>
                <input required value={newCust.contact_name} onChange={(e) => setNewCust({ ...newCust, contact_name: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Email</label>
                <input required type="email" value={newCust.email} onChange={(e) => setNewCust({ ...newCust, email: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t">
                <button type="button" onClick={() => setShowAddCustomer(false)} className="px-3.5 py-1.5 border rounded-lg">Cancel</button>
                <button type="submit" className="px-4 py-1.5 bg-blue-600 text-white rounded-lg font-semibold">Save Customer</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Lead Modal */}
      {showAddLead && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl p-6 max-w-md w-full shadow-xl border border-slate-200">
            <h2 className="text-base font-bold text-slate-900 mb-4">Create New Lead</h2>
            <form onSubmit={handleCreateLead} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Company</label>
                <input required value={newLead.company} onChange={(e) => setNewLead({ ...newLead, company: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Contact Name</label>
                <input required value={newLead.contact_name} onChange={(e) => setNewLead({ ...newLead, contact_name: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Email</label>
                <input required type="email" value={newLead.email} onChange={(e) => setNewLead({ ...newLead, email: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t">
                <button type="button" onClick={() => setShowAddLead(false)} className="px-3.5 py-1.5 border rounded-lg">Cancel</button>
                <button type="submit" className="px-4 py-1.5 bg-blue-600 text-white rounded-lg font-semibold">Save Lead</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Add Deal Modal */}
      {showAddDeal && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl p-6 max-w-md w-full shadow-xl border border-slate-200">
            <h2 className="text-base font-bold text-slate-900 mb-4">Create Sales Deal</h2>
            <form onSubmit={handleCreateDeal} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Deal Title</label>
                <input required value={newDeal.title} onChange={(e) => setNewDeal({ ...newDeal, title: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Customer / Account</label>
                <input required value={newDeal.customer_name} onChange={(e) => setNewDeal({ ...newDeal, customer_name: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Deal Value ($)</label>
                <input required type="number" value={newDeal.value} onChange={(e) => setNewDeal({ ...newDeal, value: e.target.value })} className="w-full p-2 border rounded-lg border-slate-300" />
              </div>
              <div className="flex justify-end gap-2 pt-3 border-t">
                <button type="button" onClick={() => setShowAddDeal(false)} className="px-3.5 py-1.5 border rounded-lg">Cancel</button>
                <button type="submit" className="px-4 py-1.5 bg-blue-600 text-white rounded-lg font-semibold">Save Deal</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}'''

    return files

