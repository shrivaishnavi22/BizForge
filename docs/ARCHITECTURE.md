# BizForge AI — System Architecture

## 1. System Overview

**BizForge AI** is an AI-powered, local-first Software Factory that transforms natural-language business requirements into functional, customizable, runnable business applications.

Unlike cloud-dependent code generation tools, BizForge AI operates completely on local hardware without paid cloud APIs, external LLM endpoints, or data telemetry. All requirement analysis, architecture planning, and process executions are strictly sandboxed on the user's workstation.

```mermaid
graph TD
    User["Developer / Business User"] -->|Browser HTTP:8000| WebUI["BizForge Frontend (React 19 + Tailwind)"]
    WebUI -->|REST API /api/*| Backend["FastAPI Backend Service"]
    
    subgraph "Local Workstation Environment"
        Backend -->|HTTP :11434| Ollama["Ollama AI Engine (qwen2.5-coder:1.5b)"]
        Backend -->|Atomic I/O| DBAdapter{"Persistence Layer"}
        DBAdapter -->|Primary| Mongo["MongoDB :27017"]
        DBAdapter -->|Fallback| JSONDB["JSON Flat Files (backend/data/)"]
        Backend -->|Process Detached| ProcMgr["Process & Lifecycle Manager"]
        ProcMgr -->|Port 8010+| GenApps["Generated Applications (FastAPI + React)"]
        Backend -->|AST / Diagnostics| Repair["Autonomous Error Detection & Repair"]
    end
```

---

## 2. Core Architectural Layers

### 2.1 Presentation Layer (Frontend)
- **Framework:** React 19 with Vite 8 and Tailwind CSS 3.
- **Routing:** Lightweight client-side hash and state routing with role-based view guards.
- **Components:** Modular UI system including `StatusCard`, `StatusBadge`, `Navbar`, and specialized modals for runtime logs, error diagnostics, and patch approval.
- **Unified Single-Port Deployment:** In production, compiled static assets (`frontend/dist`) are served directly by FastAPI via Starlette `StaticFiles` with a SPA fallback route.

### 2.2 Application & API Layer (Backend)
- **Framework:** FastAPI running on ASGI Uvicorn (Python 3.13).
- **Validation:** Pydantic v2 schemas for all requests, responses, and persisted models.
- **Security Middleware:** CORS protection, origin regex matching, global exception handling, and production secret enforcement.
- **Dependency Injection:** Centralized route dependencies (`app/api/deps.py`) enforcing JWT validation, user retrieval, role verification, and object ownership.

### 2.3 AI & Intelligence Layer (Ollama)
- **Engine:** Local Ollama daemon running at `http://127.0.0.1:11434`.
- **Default Model:** `qwen2.5-coder:1.5b` (optimized for 8 GB RAM machines).
- **Capabilities:**
  - *Requirement Extraction:* Parses natural language to extract domain category, user personas, functional features, and non-functional requirements.
  - *Architecture Generation:* Synthesizes API routes, database schemas, frontend views, and technology stacks.
  - *Defensive Parsing:* Multi-stage JSON extractor with regex markdown strip, repairing truncated or malformed responses.
  - *Deterministic Code Generation:* High-reliability template engine ensures syntactically valid code structures while utilizing LLM reasoning for domain modeling.

### 2.4 Persistence Layer (Dual-Adapter Architecture)
- **Database Manager (`app/db/manager.py`):** Provides a unified abstraction layer across all domain entities (Users, Projects, Revoked Tokens).
- **MongoDB Adapter (`MongoAdapter`):** Connects to `mongodb://localhost:27017` with connection pooling and PyMongo.
- **JSON File Adapter (`JSONAdapter`):** Provides zero-dependency, local-first persistence stored in `backend/data/` using atomic writes (`tempfile` + `os.replace`) to guarantee ACID properties and prevent corruption during crashes.
- **Automatic Fallback:** Gracefully switches to JSON storage if MongoDB is offline, reporting degraded connection state through health probes.

### 2.5 Software Generation Engine
- **Template Engine (`app/generation/template_engine.py`):** Houses foundational templates and domain dispatches.
- **Supported Application Templates:**
  1. *Developer Portfolio:* Showcase projects, bio, skills, and contact messages.
  2. *CRM System:* Customer management, lead pipeline, and deals tracking.
  3. *Smart Inventory Manager:* Multi-entity inventory with suppliers, stock transactions, purchase orders, sales deductions, and low-stock alerts.
  4. *Task & Kanban Board:* Visual task management with drag/move stage transitions, priorities, and deadlines.
  5. *E-Commerce Store:* Product catalog, cart management, checkout, and inventory decrementing.
  6. *Business Landing Page:* Responsive hero, feature showcase, testimonials, and lead contact forms.
- **File Manager (`app/generation/file_manager.py`):** Handles directory creation, project slugging, file reads/writes, zip packaging, and strict path traversal protection.

### 2.6 Autonomous Error Detection & Self-Repair (Phase 8)
- **Static Diagnostic Engine:** AST syntax checking for Python and JSX bracket/syntax validators.
- **Runtime Monitoring:** Captures stdout/stderr streams to `logs/` directory.
- **Patch Engine:** Computes diffs, performs backup copies before applying changes, enforces repair limits, and preserves sensitive `.env` files.
- **Human-in-the-Loop:** Proposed patches require explicit user confirmation before touching source files.

### 2.7 Security & Authorization Architecture (Phase 9 & 10)
- **Password Security:** Bcrypt hashing with random salt and strict complexity validation (minimum 8 characters, letters, and numbers/symbols).
- **JWT Authentication:** Cryptographically signed tokens with unique `jti` claims and configurable expiration.
- **Stateful Token Revocation:** Logout invalidates the token server-side in the persistence layer. Subsequent requests with revoked tokens are immediately rejected with HTTP 401.
- **Object Ownership & IDOR Protection:** Strict slug and project-id ownership checking across all project, generation, launch, logs, and repair endpoints.
- **Production Safeguards:** Startup validator halts server if default secrets or admin credentials remain enabled in production.
