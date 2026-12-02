# ===========================================================================
# BizForge AI — Production / Standalone Server Launcher (PowerShell)
# Runs FastAPI serving both Backend APIs and Frontend Static Single Page App
# ===========================================================================

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "[BizForge AI] Checking environment..." -ForegroundColor Cyan

$VenvPython = Join-Path $ScriptDir "backend\venv\Scripts\python.exe"
if (-not (Test-Path $VenvPython)) {
    Write-Error "[ERROR] Python virtual environment not found at backend\venv."
    exit 1
}

$DistIndex = Join-Path $ScriptDir "frontend\dist\index.html"
if (-not (Test-Path $DistIndex)) {
    Write-Host "[INFO] Frontend production build not found. Building frontend..." -ForegroundColor Yellow
    Set-Location (Join-Path $ScriptDir "frontend")
    & npm run build
    Set-Location $ScriptDir
}

Write-Host "[BizForge AI] Starting unified application server on http://localhost:8000 ..." -ForegroundColor Green
Set-Location (Join-Path $ScriptDir "backend")
$env:PYTHONPATH = (Join-Path $ScriptDir "backend")
& $VenvPython -m uvicorn app.main:app --host 0.0.0.0 --port 8000
