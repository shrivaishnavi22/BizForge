# BizForge AI — Deployment & Production Operations Guide

## 1. Deployment Architecture Options

BizForge AI supports three deployment topologies:

```mermaid
graph TD
    subgraph Mode1["1. Local Development"]
        DevVite["Vite Dev Server (Port 5173)"]
        DevFastAPI["FastAPI API (Port 8000)"]
        DevOllama["Local Ollama (Port 11434)"]
    end

    subgraph Mode2["2. Local Production-Like (Recommended)"]
        ProdFastAPI["FastAPI (Port 8000)\nAPI + Static SPA"]
        ProdDist["Compiled Assets (frontend/dist)"]
        ProdOllama["Local Ollama (Port 11434)"]
        ProdFastAPI --> ProdDist
    end

    subgraph Mode3["3. Remote / Hosted Deployment"]
        Nginx["Reverse Proxy (Nginx / Caddy :443)"]
        AppSvc["FastAPI Application Server"]
        RemoteOllama["Dedicated GPU Host / Ollama API"]
        Nginx --> AppSvc
        AppSvc --> RemoteOllama
    end
```

---

## 2. Mode 1: Local Development

Ideal for modifying frontend components, editing templates, or adding backend endpoints.

### Terminal 1 — Start Ollama:
```powershell
ollama serve
```

### Terminal 2 — Start FastAPI Backend:
```powershell
Set-Location "C:\Users\Vaishnavi\OneDrive\Documents\BizForge-AI\backend"
$env:PYTHONPATH = "C:\Users\Vaishnavi\OneDrive\Documents\BizForge-AI\backend"
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Terminal 3 — Start Vite Frontend:
```powershell
Set-Location "C:\Users\Vaishnavi\OneDrive\Documents\BizForge-AI\frontend"
npm run dev
```
Open **`http://localhost:5173`** in your browser.

---

## 3. Mode 2: Local Production-Like Unified Server (Single Port)

Runs both the backend API and compiled frontend Single Page Application (SPA) on a single port (**`http://localhost:8000`**).

### One-Click Launch (Windows):
Double-click `run_production.bat` or run in PowerShell:
```powershell
.\run_production.ps1
```

The script will:
1. Verify the Python virtual environment.
2. Build the frontend (`npm run build`) if `frontend/dist/` is not present.
3. Start Uvicorn serving both API routes and static frontend assets on port 8000.

---

## 4. Mode 3: Remote Server Deployment (Linux / Cloud VPS)

When hosting BizForge AI on a remote server (e.g., Ubuntu 22.04 LTS / Debian 12):

### 4.1 System Prerequisites
- **Python 3.12 or 3.13**
- **Node.js 20+** and npm
- **Ollama** installed on the server or a reachable local network GPU host.

### 4.2 Production `.env` Configuration
Create `.env` in the project root:
```env
ENVIRONMENT=production
DEBUG=false
APP_NAME=BizForge AI
APP_VERSION=0.1.0

# Security (MUST be changed from default test values)
JWT_SECRET_KEY=generate-a-cryptographically-random-64-character-hex-string
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=1440
ADMIN_DEFAULT_EMAIL=admin@yourdomain.com
ADMIN_DEFAULT_PASSWORD=ChangeThisPasswordImmediately!#2026

# Persistence
DATABASE_BACKEND=auto
MONGODB_URL=mongodb://127.0.0.1:27017

# Ollama Host (Local or internal network GPU host)
OLLAMA_BASE_URL=http://127.0.0.1:11434
DEFAULT_MODEL=qwen2.5-coder:1.5b

# CORS
ALLOWED_ORIGINS=https://bizforge.yourdomain.com
```

### 4.3 Build Frontend
```bash
cd frontend
npm install
npm run build
cd ..
```

### 4.4 Configure Systemd Service (`/etc/systemd/system/bizforge.service`)
```ini
[Unit]
Description=BizForge AI Software Factory
After=network.target

[Service]
User=bizforge
WorkingDirectory=/opt/bizforge-ai/backend
Environment="PYTHONPATH=/opt/bizforge-ai/backend"
ExecStart=/opt/bizforge-ai/backend/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

### 4.5 Configure Nginx Reverse Proxy
```nginx
server {
    listen 80;
    server_name bizforge.yourdomain.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bizforge.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/bizforge.yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/bizforge.yourdomain.com/privkey.pem;

    client_max_body_size 50M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

---

## 5. Hardware & Resource Budgeting (8 GB RAM Optimizations)

For developer laptops with 8 GB RAM:
- BizForge AI defaults to `qwen2.5-coder:1.5b`, which consumes ~1.1 GB of VRAM/RAM.
- AI requests are processed sequentially to avoid concurrent memory spikes.
- Flat-file JSON persistence consumes negligible memory (< 10 MB).
- Generated applications run in isolated, detached child processes with bounded memory footprints.
