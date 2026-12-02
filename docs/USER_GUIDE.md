# BizForge AI — User Guide

Welcome to **BizForge AI**, your local-first software factory. This guide walks you through planning, generating, validating, and launching custom business applications from natural language.

---

## 1. Getting Started

### 1.1 Start the Application
Open a terminal in the project root:
- **Production / Unified Mode:** Run `run_production.bat` (or `./run_production.ps1`).
- Open your browser to: **`http://localhost:8000`**

### 1.2 Sign In / Register
1. Click **Register** on the sign-in screen.
2. Enter your full name, email, and a secure password (minimum 8 characters, at least 1 letter, and 1 number or special character).
3. Click **Create Account** to enter the workspace.

---

## 2. Navigating the Dashboard

The **Dashboard** gives a live operational view of your local software factory:
- **Total Projects:** Count of all active and approved software plans.
- **Running Apps:** Live count of generated applications currently executing on local ports.
- **Database Persistence:** Active persistence engine (`JSON` or `MongoDB`) and health indicator.
- **Ollama AI Status:** Connectivity probe to your local Ollama daemon and loaded model.
- **AI Models:** Count of locally installed models ready for inference.
- **Recent Project Plans:** Instant shortcuts to resume existing plans.

---

## 3. Creating New Software (App Forge)

Follow the 5-step guided wizard to create any business application:

### Step 1: Describe Your Idea
- **Project Name:** Name your application (e.g. `Apex Medical Clinic`).
- **Category:** Select a business domain (CRM, Inventory, Portfolio, Task Management, E-Commerce, Landing Page, or Custom).
- **Description:** Describe what you need in plain English. For example:
  > *"A clinic appointment scheduling system for doctors and patients with patient record management, consultation notes, prescription tracking, and appointment booking calendar."*
- Click **Analyze Requirements with AI**.

### Step 2: Review & Edit Requirements
- The local AI model parses your description into:
  - Business domain and user roles (Doctor, Patient, Receptionist).
  - Functional features (Appointments, Medical Records, Prescriptions).
  - Non-functional requirements (HIPAA data privacy, local persistence).
- You can directly edit, add, or refine any requirement in the text editor.
- Click **Generate Technical Architecture**.

### Step 3: Technical Architecture Planning
- The AI synthesizes:
  - Backend API endpoints (`/api/appointments`, `/api/patients`).
  - Database schema models and relational keys.
  - Frontend screens and navigation components.
  - Technology stack (FastAPI, React, SQLite/JSON).
- Review or adjust the proposal, then click **Approve & Lock Plan**.

### Step 4: Automated Code Generation
- The software factory scaffolds the complete project structure:
  - Generates backend models, routers, and database connections.
  - Generates React frontend pages, forms, and tables.
  - Creates configuration, README, and dependency specifications.
- Watch real-time progress indicators as each module is written and verified.

### Step 5: Validation & Launch
- Automated syntax validation runs across all Python and JSX files.
- Click **Launch Application** to start backend and frontend services.
- Click **Open Application** to open the live running system in a new browser tab!

---

## 4. Managing Generated Applications

Navigate to **Generated Apps** in the sidebar to inspect all local applications:
- **Running Status:** View active PIDs, port numbers, and health indicators.
- **Launch / Stop / Restart:** Start or terminate applications with one click.
- **Live Logs:** View real-time backend and frontend console outputs in the log viewer.
- **Inspect Code:** Browse directory trees and inspect individual generated source files.
- **Download ZIP:** Export the entire project as a standalone `.zip` archive to run anywhere.

---

## 5. Autonomous Error Detection & Self-Repair (Phase 8)

If an application encounters an error during startup or execution:
1. Click **Diagnose & Auto-Fix** next to the project.
2. The diagnostic engine inspects static syntax, missing dependencies, and runtime errors.
3. If an issue is discovered, BizForge generates a **Repair Proposal** with a unified diff preview showing proposed code modifications.
4. **Human Approval:** Review the proposed changes.
5. Click **Apply Patch**: BizForge creates an automatic safety backup, applies the fix, and re-validates the application.

---

## 6. Managing Local AI Models

Visit the **AI Models** screen to:
- Test the connection to the Ollama service.
- View all models downloaded on your machine and their sizes.
- Select the active model for code planning (default: `qwen2.5-coder:1.5b`).
- View terminal instructions for downloading additional models:
  ```powershell
  ollama pull qwen2.5-coder:1.5b
  ollama pull qwen2.5-coder:7b
  ```
