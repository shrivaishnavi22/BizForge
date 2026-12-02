# BizForge AI — API Reference Manual

Base URL: `http://localhost:8000/api`

All API endpoints follow RESTful conventions and return standardized JSON responses:
```json
{
  "status": "success",
  "data": { ... },
  "message": "Optional descriptive message"
}
```

---

## 1. Authentication & Session Management (`/api/auth`)

### `POST /api/auth/register`
Creates a standard user account. Role is strictly assigned as `USER`.
- **Request Body:**
  ```json
  {
    "email": "user@example.com",
    "password": "StrongPassword123!",
    "full_name": "Jane Doe"
  }
  ```
- **Response (201 Created):**
  ```json
  {
    "status": "success",
    "data": { "id": "usr_...", "email": "user@example.com", "role": "user" }
  }
  ```

### `POST /api/auth/login`
Authenticates user credentials and issues an HS256 JWT access token.
- **Request Body:**
  ```json
  {
    "email": "user@example.com",
    "password": "StrongPassword123!"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "status": "success",
    "data": {
      "access_token": "eyJhbGciOi...",
      "token_type": "bearer",
      "user": { "id": "usr_...", "email": "user@example.com", "role": "user" }
    }
  }
  ```

### `POST /api/auth/logout`
Revokes the current JWT on the server persistence layer.
- **Headers:** `Authorization: Bearer <token>`
- **Response (200 OK):**
  ```json
  {
    "status": "success",
    "message": "Successfully logged out. Token revoked."
  }
  ```

### `GET /api/auth/me`
Retrieves the profile of the authenticated user.
- **Headers:** `Authorization: Bearer <token>`
- **Response (200 OK):** Returns current user object.

### `PUT /api/auth/profile`
Updates user personal details (`full_name`, `email`).
- **Headers:** `Authorization: Bearer <token>`

### `POST /api/auth/change-password`
Changes account password after verifying current credentials.
- **Headers:** `Authorization: Bearer <token>`
- **Request Body:** `{ "current_password": "...", "new_password": "..." }`

---

## 2. Health & Monitoring (`/api/health`)

### `GET /api/health`
Liveness check probe. Returns HTTP 200 if the server is healthy.

### `GET /api/health/db`
Persistence engine health probe.
- **Response (200 OK):**
  ```json
  {
    "status": "success",
    "data": {
      "configured_backend": "auto",
      "active_backend": "json",
      "connected": true,
      "mongodb_available": false,
      "mongodb_url": "offline"
    }
  }
  ```

---

## 3. Local AI Engine (`/api/ai`)

### `GET /api/ai/status`
Checks local Ollama service availability and reports active model.

### `GET /api/ai/models`
Returns list of all models downloaded locally in Ollama.

### `POST /api/ai/select-model`
Sets active model for requirement analysis and architecture generation.
- **Request Body:** `{ "model_name": "qwen2.5-coder:1.5b" }`

### `POST /api/ai/test-connection`
Executes an immediate completion probe to verify model inference.

---

## 4. Software Planning & Architecture (`/api/projects`)

### `POST /api/projects/analyze`
Extracts structured functional requirements from natural language.
- **Request Body:**
  ```json
  {
    "project_name": "Smart Inventory Manager",
    "category": "Inventory Management",
    "description": "Manage products, suppliers, purchase orders, sales deductions, and low-stock alerts.",
    "model_name": "qwen2.5-coder:1.5b"
  }
  ```

### `POST /api/projects/generate-architecture`
Generates comprehensive technical architecture proposal.

### `GET /api/projects`
Lists all saved project plans for the authenticated user. Supports `?search=`, `?category=`, `?status=`.

### `GET /api/projects/{projectId}`
Retrieves a specific project plan.

### `PUT /api/projects/{projectId}`
Updates requirement analysis or architecture specification.

### `POST /api/projects/{projectId}/approve`
Approves and locks a project plan for code generation.

### `DELETE /api/projects/{projectId}`
Deletes a project plan.

### `GET /api/projects/stats`
Aggregated statistics: total projects, approved counts, categories.

---

## 5. Software Generation Engine (`/api/generation`)

### `POST /api/generation/start`
Triggers generation pipeline from an approved project plan.
- **Request Body:** `{ "project_id": "proj_..." }`

### `GET /api/generation/{generationId}/status`
Monitors real-time generation progress and stages.

### `GET /api/generation/{generationId}/files`
Retrieves manifest of generated source files.

### `POST /api/generation/{generationId}/validate`
Runs automated syntax and configuration validation on generated files.

### `POST /api/generation/{generationId}/launch`
Starts the generated application on allocated local ports.

### `POST /api/generation/{generationId}/stop`
Stops running application processes.

---

## 6. Generated Projects Management (`/api/generated-projects`)

### `GET /api/generated-projects`
Lists all generated applications on disk with running status and port allocations.

### `GET /api/generated-projects/{projectSlug}`
Retrieves file tree structure and metadata.

### `GET /api/generated-projects/{projectSlug}/file?path=...`
Reads source code of an individual file.

### `GET /api/generated-projects/{projectSlug}/download`
Streams entire generated project as a `.zip` archive.

---

## 7. Autonomous Error Detection & Repair (`/api/phase8`)

### `GET /api/phase8/{projectSlug}/detailed-status`
Comprehensive process, port, and PID status for frontend and backend.

### `GET /api/phase8/{projectSlug}/validate`
Runs multi-layer validation (static syntax, missing packages, port conflicts).

### `GET /api/phase8/{projectSlug}/errors`
Lists all active detected issues in the project.

### `POST /api/phase8/{projectSlug}/auto-fix`
Analyzes errors and generates patch proposals with diff previews.

### `POST /api/phase8/{projectSlug}/apply-patch`
Applies an approved patch to the project with automatic safety backup.

### `GET /api/phase8/{projectSlug}/repair-history`
Lists all past repair operations, modified files, and outcomes.

### `GET /api/phase8/{projectSlug}/logs/{logType}`
Streams raw logs (`backend`, `frontend`, `repair`).
