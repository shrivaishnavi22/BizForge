# BizForge AI — AI-Powered Local-First Software Factory

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.0-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20First-000000?logo=ollama&logoColor=white)](https://ollama.ai)
[![License](https://img.shields.io/badge/License-Proprietary-blue.svg)]()

> **BizForge AI** is an AI-powered Software Factory that transforms natural-language business requirements into structured, functional, customizable business applications through AI-assisted analysis, technical architecture planning, automated code generation, syntax validation, autonomous error detection, and local execution.

All code generation and AI reasoning run **100% locally** on your computer via Ollama. **Zero cloud APIs. Zero paid tokens. Zero data telemetry.**

---

## 🌟 Core Highlights

- 🧠 **Local-First AI Intelligence:** Powered by Ollama (`qwen2.5-coder:1.5b`) — runs smoothly on 8 GB RAM laptops.
- 📐 **Interactive Software Planning:** 5-step wizard transforms plain English descriptions into requirements blueprints and architectural specifications.
- 🏭 **Deterministic Code Generation:** Scaffolds full-stack applications with FastAPI backends, database models, and React 19 frontends across 6 domain templates.
- 🛡️ **Phase 8 Autonomous Error Detection & Self-Repair:** Identifies static/runtime errors, proposes diff patches, requires explicit user approval, and creates safety backups before modifying code.
- 🔐 **Phase 9 Enterprise Security & Persistence:** Bcrypt password encryption, JWT authentication with server-side revocation, strict RBAC, and cross-user IDOR protection. Dual-adapter persistence (MongoDB + atomic JSON flat-files).
- 🚀 **Phase 10 Production Hardening:** Unified single-port deployment (port 8000), SPA static asset serving, and startup security gates.

---

## 🏗️ Supported Application Templates

BizForge AI deterministically generates complete, runnable applications across six primary business archetypes:

1. **Portfolio Website:** Professional showcases with project showcases, skill matrices, bio, and contact messaging.
2. **Customer Relationship Management (CRM):** Lead pipelines, customer directories, deal stages, and revenue metrics.
3. **Smart Inventory Manager:** Product catalogs, vendor management, purchase orders (stock increment), sales orders (stock deduction), and low-stock alerts.
4. **Task & Kanban Management:** Drag-and-drop workflow stages (`Backlog` → `To Do` → `In Progress` → `Review` → `Done`) with priority tagging.
5. **E-Commerce Application:** Product catalog, slide-out cart, order processing, and stock consistency.
6. **Business Landing Page:** Responsive hero sections, value proposition cards, social proof, and inquiry capture.

*For custom domain prompts (e.g. Clinic, School, Restaurant, Expense Tracking), the AI extracts domain models and maps them into an extensible architectural skeleton.*

---

## 🛠️ Verified Technology Stack

| Layer | Technology | Verified Version | Purpose |
|---|---|---|---|
| **Frontend** | React | 19.0.0 | Interactive single-page web UI |
| **Build Tool** | Vite | 8.3.6 | Lightning-fast ESM bundler |
| **Styling** | Tailwind CSS | 3.4.17 | Modern utility-first CSS |
| **Backend** | FastAPI | 0.115.11 | High-performance ASGI Python framework |
| **Server** | Uvicorn | 0.34.0 | ASGI web server |
| **Runtime** | Python | 3.13.17 | Backend runtime environment |
| **Validation** | Pydantic | 2.10.6 | Strict schema and data validation |
| **Security** | Passlib & PyJWT | 1.7.4 / 2.10.1 | Bcrypt hashing and HS256 JWT tokens |
| **AI Inference** | Ollama | Local Daemon | Local LLM inference (`qwen2.5-coder:1.5b`) |
| **Persistence** | PyMongo / JSON | 4.11.2 / Native | Dual-mode persistence with atomic writes |

---

## 🚀 Quick Start Guide

### Prerequisites
1. **Python 3.12+ or 3.13+** installed and on your PATH.
2. **Node.js 20+** installed.
3. **Ollama** installed and running:
   ```bash
   ollama pull qwen2.5-coder:1.5b
   ollama serve
   ```

### 1-Click Launch (Unified Production-Like Mode)
Double-click `run_production.bat` (or execute `.\run_production.ps1` in PowerShell):
```powershell
.\run_production.ps1
```
Open **`http://localhost:8000`** in your browser.

### Development Mode (Separate Frontend & Backend)
- **Backend (Port 8000):**
  ```powershell
  cd backend
  .\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
  ```
- **Frontend (Port 5173):**
  ```powershell
  cd frontend
  npm run dev
  ```

---

## 🧪 Automated Testing & Verification

The codebase includes 92 automated tests across all phases:

```powershell
Set-Location "backend"
$env:PYTHONPATH = (Get-Location).Path
.\venv\Scripts\python.exe -m pytest tests\ -v
```

**Status:**
`91 passed, 1 skipped (offline MongoDB probe), 0 failed` across 141 seconds of comprehensive testing.

---

## 📚 Complete Documentation

Detailed technical references are available in the [`docs/`](docs/) directory:

- 🏛️ [**System Architecture (`docs/ARCHITECTURE.md`)**](docs/ARCHITECTURE.md) — Comprehensive technical design, diagrams, and subsystems.
- 📡 [**API Reference (`docs/API_DOCUMENTATION.md`)**](docs/API_DOCUMENTATION.md) — All REST endpoints, schemas, and examples.
- 🔒 [**Security Guide (`docs/SECURITY.md`)**](docs/SECURITY.md) — Authentication, RBAC, IDOR matrix, and threat modeling.
- 🧪 [**Testing Guide (`docs/TESTING.md`)**](docs/TESTING.md) — Test suites, commands, and verification procedures.
- 📖 [**User Guide (`docs/USER_GUIDE.md`)**](docs/USER_GUIDE.md) — End-to-end walkthrough from planning to launching.
- 🌐 [**Deployment Guide (`docs/DEPLOYMENT.md`)**](docs/DEPLOYMENT.md) — Local, unified, and Linux server deployment setups.
- 📦 [**Supported Templates (`docs/SUPPORTED_TEMPLATES.md`)**](docs/SUPPORTED_TEMPLATES.md) — Detailed specifications for all 6 application templates.

---

## ⚖️ License & Confidentiality

BizForge AI is an internal, local-first proprietary software factory. Developed with Google Antigravity.
