@echo off
REM ===========================================================================
REM BizForge AI — Production / Standalone Server Launcher (Windows)
REM Runs FastAPI serving both Backend APIs and Frontend Static Single Page App
REM ===========================================================================

echo [BizForge AI] Checking environment...
cd /d "%~dp0"

IF NOT EXIST "backend\venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at backend\venv.
    echo Please create it and install requirements:
    echo   cd backend ^&^& python -m venv venv ^&^& venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

IF NOT EXIST "frontend\dist\index.html" (
    echo [INFO] Frontend production build not found. Building frontend now...
    cd frontend
    call npm run build
    cd ..
)

echo [BizForge AI] Starting unified application server on http://localhost:8000 ...
cd backend
set PYTHONPATH=%cd%
venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
