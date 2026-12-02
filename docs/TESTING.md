# BizForge AI — Comprehensive Testing Guide

## 1. Testing Philosophy

BizForge AI adheres to strict automated testing standards:
1. **Real Execution:** Tests exercise real filesystem writes, real SQLite/JSON persistence, real subprocess creation, and real HTTP responses. Fake mocks or synthetic successes are prohibited.
2. **Deterministic & Isolated:** Each test manages its own workspace artifacts or cleans up temporary records to prevent test pollution.
3. **Hardware-Aware:** Process lifecycles and AI probes run sequentially to honor the 8 GB RAM target budget on developer laptops.

---

## 2. Test Suite Architecture

The backend test suite is located in `backend/tests/` and structured into 9 modular suites:

| Suite File | Scope / Focus |
|---|---|
| `test_api.py` | Core health endpoints, Ollama reachability probe, models listing. |
| `test_phase2.py` | Requirement analysis, Pydantic validation, project CRUD, approval workflow. |
| `test_phase3.py` | Code generation engine, file manager traversal checks, template completeness. |
| `test_phase5.py` | Domain classification, model switching, defensive JSON heuristic recovery. |
| `test_phase6_generation.py` | Generation pipelines for Portfolio, CRM, Inventory, process lifecycles. |
| `test_phase7_multiproject.py` | 7-prompt domain classification, slug collision handling, process isolation. |
| `test_phase8_error_detection.py` | AST syntax diagnostics, auto-fix proposals, diff generation, patch application. |
| `test_phase9_auth.py` | User registration, password complexity, JWT revocation, RBAC, IDOR matrix, persistence. |
| `test_phase10_release.py` | Production security validation, SPA static serving, 6-template verification, domain dispatch. |

---

## 3. Running Backend Tests

All tests are executed using `pytest` inside the Python 3.13 virtual environment.

### Run Complete Regression Suite
```powershell
Set-Location "C:\Users\Vaishnavi\OneDrive\Documents\BizForge-AI\backend"
$env:PYTHONPATH = "C:\Users\Vaishnavi\OneDrive\Documents\BizForge-AI\backend"
.\venv\Scripts\python.exe -m pytest tests\ -v
```

### Run Specific Test Suite (e.g. Phase 10)
```powershell
.\venv\Scripts\python.exe -m pytest tests\test_phase10_release.py -v
```

### Run Security & IDOR Tests (Phase 9)
```powershell
.\venv\Scripts\python.exe -m pytest tests\test_phase9_auth.py -v -k "security or idor or role"
```

---

## 4. Frontend Production Build Verification

Verify that React 19 frontend components compile without JSX/JavaScript syntax errors or unresolved imports:

```powershell
Set-Location "C:\Users\Vaishnavi\OneDrive\Documents\BizForge-AI\frontend"
.\node_modules\.bin\vite.cmd build
```

Expected output:
```text
✓ 34 modules transformed.
dist/index.html                   0.46 kB │ gzip:  0.30 kB
dist/assets/index-*.css          41.58 kB │ gzip:  8.06 kB
dist/assets/index-*.js          389.08 kB │ gzip: 99.99 kB
✓ built in ~300ms
```

---

## 5. Negative & Error Handling Scenarios Tested

- **Expired & Revoked Tokens:** Requests with logged-out JWTs return HTTP 401 Unauthorized.
- **Cross-User Project Tampering:** Direct HTTP requests attempting to read, update, launch, stop, or patch another user's project return HTTP 403 Forbidden.
- **Path Traversal Attacks:** Attempting to write files outside project directories (e.g., `../../target.py`) raises `ValueError` and returns HTTP 400.
- **Default Secret Safeguards:** Running with `ENVIRONMENT=production` and default passwords halts backend initialization.
- **Ollama Offline Fallback:** Graceful error messages and diagnostic guidance are provided when the local AI model service is unavailable.
