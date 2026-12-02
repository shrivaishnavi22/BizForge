"""
Business Website & Landing Page Template Generator.
Generates a complete, runnable high-converting SaaS & Business landing page:
- Hero with CTA & conversion triggers
- Product / Services showcase
- Interactive Pricing plans
- Customer Testimonials
- Working Lead Inquiry capture form with backend persistence
- Admin inquiries dashboard
- React 19 + Tailwind CSS frontend
"""
from typing import Any, Dict


def get_landing_files(project_name: str = "Apex Solutions", project_plan: Dict[str, Any] = None) -> Dict[str, str]:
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
        "SECRET_KEY=landing-secret-key-32chars-min\n"
        "ALLOW_ORIGINS=http://localhost:5180,http://localhost:5173\n"
    )

    files["README.md"] = f"""# {project_name}

A high-converting Business Website & Landing Page platform built with **FastAPI**, **React 19**, and **Tailwind CSS**.

## Features

- **Hero & Conversion**: Interactive CTA buttons, proof stats, and modern gradient aesthetics.
- **Service Offerings**: Solutions breakdown with feature cards.
- **Pricing Matrix**: Tiered pricing packages with feature comparisons.
- **Inquiry Capture**: Interactive contact form storing leads in the backend.
- **Admin Lead Inquiries**: Secure portal to inspect client inquiries and company leads.
"""

    files["run_app.py"] = '''"""
Convenience launcher for generated Business Landing Page.
"""
import sys
import subprocess
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"

def main():
    print("=" * 60)
    print("  Starting Apex Solutions Landing Page...")
    print("  Backend API:  http://localhost:8010")
    print("  Swagger Docs: http://localhost:8010/docs")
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
    secret_key: str = "landing-secret-key-32chars-min-change"
    access_token_expire_minutes: int = 60 * 24
    allow_origins: str = "http://localhost:5180,http://localhost:5173,http://127.0.0.1:5180,http://127.0.0.1:5173"
    allowed_origins: Optional[str] = None

    @property
    def cors_origins(self) -> list[str]:
        raw = self.allowed_origins if self.allowed_origins is not None else self.allow_origins
        return [o.strip() for o in raw.split(",") if o.strip()]

settings = Settings()
'''

    files["backend/app/core/database.py"] = '''import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"
DATA_FILE = DATA_DIR / "landing_data.json"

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
            "inquiries": [
                {
                    "id": "inq-1",
                    "name": "David Sterling",
                    "email": "david@acmecorp.com",
                    "company": "Acme Global",
                    "message": "Interested in enterprise deployment and dedicated SLA support.",
                    "status": "New",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            ],
            "testimonials": [
                {
                    "id": "t-1",
                    "client": "Sarah Jenkins",
                    "role": "CTO, CloudScale",
                    "quote": "BizForge accelerated our infrastructure automation and halved our delivery cycles.",
                },
                {
                    "id": "t-2",
                    "client": "Mark Cuban",
                    "role": "Founder, HyperDrive",
                    "quote": "The cleanest architecture and fastest local-first developer experience we have used.",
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

    def insert(self, collection: str, doc: Dict[str, Any]) -> Dict[str, Any]:
        if "id" not in doc:
            doc["id"] = "inq-" + str(uuid.uuid4())[:8]
        if "created_at" not in doc:
            doc["created_at"] = datetime.now(timezone.utc).isoformat()
        if collection not in self.data:
            self.data[collection] = []
        self.data[collection].append(doc)
        self._save()
        return doc

db = DocumentStore()
'''

    files["backend/app/api/routes/inquiries.py"] = '''from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.core.database import db

router = APIRouter()

class InquiryCreate(BaseModel):
    name: str
    email: str
    company: Optional[str] = ""
    message: str

@router.get("")
def list_inquiries():
    return db.find_all("inquiries")

@router.post("")
def submit_inquiry(req: InquiryCreate):
    doc = req.model_dump()
    doc["status"] = "New"
    created = db.insert("inquiries", doc)
    return created
'''

    files["backend/app/main.py"] = '''from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from app.core.config import settings
from app.api.routes import inquiries

app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"^https?://(localhost|127\\.0\\.0\\.1)(:[0-9]+)?$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(inquiries.router, prefix="/api/inquiries", tags=["Inquiries"])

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

@pytest.mark.asyncio
async def test_inquiry_submission():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post("/api/inquiries", json={
            "name": "Alice Smith",
            "email": "alice@startup.io",
            "company": "Startup Labs",
            "message": "We would like to book a platform demo."
        })
        assert res.status_code == 200
        assert res.json()["name"] == "Alice Smith"
'''

    # --- FRONTEND ---
    files["frontend/package.json"] = '''{
  "name": "landing-frontend",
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

async function apiCall(endpoint, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...options.headers };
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
  submitInquiry: (data) => apiCall('/inquiries', { method: 'POST', body: JSON.stringify(data) }),
  getInquiries: () => apiCall('/inquiries'),
};'''

    files["frontend/src/App.jsx"] = '''import { useState, useEffect } from 'react';
import { api } from './services/api';

export default function App() {
  const [inquiryForm, setInquiryForm] = useState({ name: '', email: '', company: '', message: '' });
  const [inquiryStatus, setInquiryStatus] = useState(null);
  const [showAdmin, setShowAdmin] = useState(false);
  const [inquiriesList, setInquiriesList] = useState([]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setInquiryStatus('Submitting...');
    const res = await api.submitInquiry(inquiryForm);
    if (res.data) {
      setInquiryStatus('Thank you! Your business inquiry has been recorded.');
      setInquiryForm({ name: '', email: '', company: '', message: '' });
    } else {
      setInquiryStatus('Error submitting inquiry. Please try again.');
    }
  };

  const loadInquiries = async () => {
    const res = await api.getInquiries();
    if (res.data) setInquiriesList(res.data);
  };

  useEffect(() => {
    if (showAdmin) loadInquiries();
  }, [showAdmin]);

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col font-sans">
      {/* Navbar */}
      <header className="sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <span className="w-8 h-8 rounded-lg bg-indigo-600 text-white font-bold flex items-center justify-center text-sm shadow-xs">
              ⚡
            </span>
            <span className="text-lg font-bold text-slate-900">__PROJECT_NAME__</span>
          </div>

          <nav className="flex items-center gap-5 text-xs font-semibold text-slate-600">
            <a href="#solutions" className="hover:text-indigo-600">Solutions</a>
            <a href="#pricing" className="hover:text-indigo-600">Pricing</a>
            <a href="#contact" className="hover:text-indigo-600">Contact</a>
            <button
              onClick={() => setShowAdmin(!showAdmin)}
              className="px-3 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-100 font-bold text-slate-700"
            >
              {showAdmin ? 'View Site' : 'Admin Leads'}
            </button>
            <a
              href="#contact"
              className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-bold shadow-xs transition-colors"
            >
              Get Started
            </a>
          </nav>
        </div>
      </header>

      {showAdmin ? (
        <main className="max-w-5xl mx-auto px-4 sm:px-6 py-12 flex-1 w-full space-y-6">
          <div className="flex items-center justify-between border-b pb-4">
            <h2 className="text-xl font-bold text-slate-900">Inbound Business Leads ({inquiriesList.length})</h2>
            <button onClick={() => setShowAdmin(false)} className="text-xs font-semibold text-indigo-600 hover:underline">← Back to Site</button>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 divide-y divide-slate-100 p-4">
            {inquiriesList.map((inq) => (
              <div key={inq.id} className="py-3 text-xs flex flex-col sm:flex-row justify-between gap-2">
                <div>
                  <p className="font-bold text-slate-900">{inq.name} <span className="text-slate-400 font-normal">({inq.email})</span></p>
                  <p className="text-[11px] text-slate-500 font-semibold">{inq.company}</p>
                  <p className="text-slate-700 mt-1">{inq.message}</p>
                </div>
                <span className="text-[10px] text-slate-400 whitespace-nowrap">{inq.created_at ? new Date(inq.created_at).toLocaleDateString() : ''}</span>
              </div>
            ))}
          </div>
        </main>
      ) : (
        <main className="flex-1 space-y-20 pb-20">
          {/* Hero Section */}
          <section className="max-w-5xl mx-auto px-4 sm:px-6 pt-16 sm:pt-24 text-center space-y-6">
            <span className="px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 text-xs font-bold uppercase tracking-wider">
              Accelerate Enterprise Growth
            </span>
            <h1 className="text-4xl sm:text-6xl font-extrabold text-slate-900 tracking-tight leading-tight">
              Intelligent Software for Modern Business Excellence
            </h1>
            <p className="text-base sm:text-lg text-slate-600 max-w-2xl mx-auto leading-relaxed">
              Empower your teams with autonomous operational intelligence, automated workflows, and high-performance software architecture.
            </p>
            <div className="flex items-center justify-center gap-3 pt-2">
              <a href="#contact" className="px-6 py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-sm shadow-md transition-colors">Request a Consultation</a>
              <a href="#pricing" className="px-6 py-3 rounded-xl border border-slate-300 hover:bg-slate-100 text-slate-700 font-bold text-sm transition-colors">Explore Plans</a>
            </div>
          </section>

          {/* Solutions Grid */}
          <section id="solutions" className="max-w-7xl mx-auto px-4 sm:px-6 space-y-8">
            <div className="text-center space-y-2">
              <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">Tailored Enterprise Solutions</h2>
              <p className="text-xs sm:text-sm text-slate-500">Engineered to scale seamlessly from startup to enterprise</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-2xs space-y-3">
                <div className="w-10 h-10 rounded-xl bg-blue-50 text-blue-600 flex items-center justify-center font-bold text-lg">📊</div>
                <h3 className="font-bold text-slate-900 text-base">Autonomous Analytics</h3>
                <p className="text-xs text-slate-600 leading-relaxed">Gain immediate visibility into conversion funnels, operational capacity, and cash flow trends.</p>
              </div>
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-2xs space-y-3">
                <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold text-lg">⚡</div>
                <h3 className="font-bold text-slate-900 text-base">Workflow Automation</h3>
                <p className="text-xs text-slate-600 leading-relaxed">Automate repetitive customer follow-ups, invoices, notifications, and cross-team workflows.</p>
              </div>
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-2xs space-y-3">
                <div className="w-10 h-10 rounded-xl bg-purple-50 text-purple-600 flex items-center justify-center font-bold text-lg">🔒</div>
                <h3 className="font-bold text-slate-900 text-base">Enterprise Security</h3>
                <p className="text-xs text-slate-600 leading-relaxed">Complete data isolation, local-first storage encryption, and comprehensive role-based access.</p>
              </div>
            </div>
          </section>

          {/* Pricing Section */}
          <section id="pricing" className="max-w-6xl mx-auto px-4 sm:px-6 space-y-8">
            <div className="text-center space-y-2">
              <h2 className="text-2xl sm:text-3xl font-bold text-slate-900">Transparent, Scalable Pricing</h2>
              <p className="text-xs sm:text-sm text-slate-500">Choose the ideal plan to accelerate your team</p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-2xs space-y-4">
                <h3 className="font-bold text-slate-900 text-base">Starter</h3>
                <p className="text-3xl font-extrabold text-slate-900">$49<span className="text-xs text-slate-500 font-normal">/mo</span></p>
                <ul className="text-xs text-slate-600 space-y-2 border-t pt-4">
                  <li>✓ Up to 5 team members</li>
                  <li>✓ Real-time dashboards</li>
                  <li>✓ Standard email support</li>
                </ul>
                <a href="#contact" className="block text-center py-2.5 rounded-lg border border-indigo-600 text-indigo-600 font-bold text-xs hover:bg-indigo-50">Select Plan</a>
              </div>
              <div className="bg-indigo-600 text-white p-6 rounded-2xl shadow-md space-y-4 relative">
                <span className="absolute -top-3 right-6 px-2.5 py-0.5 rounded-full bg-emerald-400 text-slate-900 text-[10px] font-extrabold uppercase">Most Popular</span>
                <h3 className="font-bold text-white text-base">Growth</h3>
                <p className="text-3xl font-extrabold text-white">$149<span className="text-xs text-indigo-200 font-normal">/mo</span></p>
                <ul className="text-xs text-indigo-100 space-y-2 border-t border-indigo-500 pt-4">
                  <li>✓ Unlimited team members</li>
                  <li>✓ Custom API integrations</li>
                  <li>✓ Automated AI workflows</li>
                  <li>✓ Priority 24/7 SLA</li>
                </ul>
                <a href="#contact" className="block text-center py-2.5 rounded-lg bg-white text-indigo-700 font-bold text-xs hover:bg-indigo-50 shadow-sm">Select Plan</a>
              </div>
              <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-2xs space-y-4">
                <h3 className="font-bold text-slate-900 text-base">Enterprise</h3>
                <p className="text-3xl font-extrabold text-slate-900">Custom</p>
                <ul className="text-xs text-slate-600 space-y-2 border-t pt-4">
                  <li>✓ Dedicated infrastructure</li>
                  <li>✓ Custom local LLM fine-tuning</li>
                  <li>✓ On-premise air-gapped deployment</li>
                </ul>
                <a href="#contact" className="block text-center py-2.5 rounded-lg border border-slate-300 text-slate-700 font-bold text-xs hover:bg-slate-50">Contact Sales</a>
              </div>
            </div>
          </section>

          {/* Contact / Inquiries Form */}
          <section id="contact" className="max-w-xl mx-auto bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-4">
            <div className="text-center">
              <h2 className="text-2xl font-bold text-slate-900">Get in Touch</h2>
              <p className="text-xs text-slate-500 mt-1">Speak with our solutions team to plan your deployment</p>
            </div>

            {inquiryStatus && <div className="p-3 bg-indigo-50 border border-indigo-200 text-indigo-900 text-xs rounded-lg font-bold">{inquiryStatus}</div>}

            <form onSubmit={handleSubmit} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Your Name *</label>
                <input required value={inquiryForm.name} onChange={(e) => setInquiryForm({ ...inquiryForm, name: e.target.value })} className="w-full px-3 py-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Work Email *</label>
                <input required type="email" value={inquiryForm.email} onChange={(e) => setInquiryForm({ ...inquiryForm, email: e.target.value })} className="w-full px-3 py-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Company Name</label>
                <input value={inquiryForm.company} onChange={(e) => setInquiryForm({ ...inquiryForm, company: e.target.value })} className="w-full px-3 py-2 border rounded-lg border-slate-300" />
              </div>
              <div>
                <label className="block font-semibold text-slate-700 mb-1">Project Details *</label>
                <textarea required rows={3} value={inquiryForm.message} onChange={(e) => setInquiryForm({ ...inquiryForm, message: e.target.value })} className="w-full px-3 py-2 border rounded-lg border-slate-300" />
              </div>
              <button type="submit" className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white font-bold rounded-lg text-xs shadow-xs transition-colors">
                Submit Consultation Request
              </button>
            </form>
          </section>
        </main>
      )}

      <footer className="border-t border-slate-200 bg-white py-6 text-center text-xs text-slate-500">
        <p>© 2026 __PROJECT_NAME__. All rights reserved.</p>
      </footer>
    </div>
  );
}'''.replace('__PROJECT_NAME__', project_name)

    return files
