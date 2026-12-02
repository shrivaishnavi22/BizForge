# BizForge AI — Security Architecture & Verification

## 1. Security Philosophy & Threat Model

BizForge AI is architected as a **local-first software factory**. All AI inference and application code generation run strictly within the developer's workstation.

### Key Security Principles:
1. **Zero External Data Transmission:** No user requirements, source code, or configuration keys are ever sent to external cloud APIs or third parties.
2. **Defensive by Default:** Public registration is restricted to standard user privileges; administrative capabilities cannot be claimed via client-controlled inputs.
3. **Strict Resource Ownership:** Users may only inspect, generate, launch, stop, and repair applications they own.
4. **Human-in-the-Loop Auto-Repair:** The autonomous repair engine cannot silently modify source code or sensitive configuration files without explicit user review.

---

## 2. Authentication & Credential Management

- **Password Hashing:** Passwords are encrypted using `bcrypt` with a dynamically generated salt (`gensalt()`). Plaintext passwords are never stored or logged.
- **Password Complexity:** Enforced at registration and password-change endpoints:
  - Minimum 8 characters.
  - At least one alphabetical letter.
  - At least one digit or special character.
- **JWT Architecture:** HS256 algorithm with configurable expiration (`JWT_ACCESS_TOKEN_EXPIRE_MINUTES`). Tokens carry a cryptographically random UUID `jti` (JWT ID).
- **Server-Side Token Revocation:** Upon calling `POST /api/auth/logout`, the token's `jti` is permanently committed to the revocation blacklist table. Subsequent requests bearing revoked tokens are rejected with HTTP 401 Unauthorized.

---

## 3. Authorization & Insecure Direct Object Reference (IDOR) Protection

BizForge AI implements multi-layer authorization checks in `app/api/deps.py`:

```python
def check_project_ownership(project: ProjectInDB, current_user: Optional[UserInDB]) -> None:
    # Unauthenticated access to user projects is strictly blocked with 401
    # Users accessing another user's project are blocked with 403 Forbidden
```

### IDOR Verification Matrix

| Endpoint Domain | Operation | Cross-User Behavior | Status |
|---|---|---|---|
| `/api/projects/{id}` | Read / Edit / Delete Plan | HTTP 403 Forbidden | **PASS** |
| `/api/generation/start` | Trigger Code Generation | HTTP 403 Forbidden | **PASS** |
| `/api/generated-projects/{slug}` | Browse Project Files | HTTP 403 Forbidden | **PASS** |
| `/api/generated-projects/{slug}/download` | Download ZIP Archive | HTTP 403 Forbidden | **PASS** |
| `/api/phase8/{slug}/launch-validated` | Launch Local Server | HTTP 403 Forbidden | **PASS** |
| `/api/phase8/{slug}/stop` | Terminate Application | HTTP 403 Forbidden | **PASS** |
| `/api/phase8/{slug}/logs/{type}` | Read Process Logs | HTTP 403 Forbidden | **PASS** |
| `/api/phase8/{slug}/auto-fix` | Propose Code Patches | HTTP 403 Forbidden | **PASS** |
| `/api/phase8/{slug}/apply-patch` | Apply Code Changes | HTTP 403 Forbidden | **PASS** |

---

## 4. Filesystem & Path Traversal Protection

- **Workspace Sandboxing:** All generated projects are strictly confined to `generated_projects/<slug>/`.
- **Slug Sanitization:** `sanitize_project_name()` strips dots, path separators (`/`, `\`), and shell special characters.
- **Directory Traversal Prevention:** `file_manager.py` resolves canonical paths against workspace roots. Any path attempting to escape via `../` raises a `ValueError` and is rejected with HTTP 400.
- **Protected Files:** Sensitive files like `.env`, `node_modules`, and `.git` are blacklisted from direct modification and auto-repair routines.

---

## 5. Autonomous Auto-Fix Safeguards (Phase 8)

1. **Pre-Repair Backup:** An automated backup is created in `.backups/` before any patch is applied.
2. **Patch Preview & Diffs:** Changes are presented as a unified diff for user inspection.
3. **Explicit User Approval:** Patches are never applied autonomously in the background; user confirmation is strictly required.
4. **Repair Attempt Limits:** Prevents runaway repair loops if a fix fails revalidation.

---

## 6. Production Hardening & Secret Safeguards

The backend configuration includes an automated production gate (`validate_production_security()`):
- If `ENVIRONMENT=production`, the application halts startup if `JWT_SECRET_KEY` remains the development test string.
- Halts startup if `ADMIN_DEFAULT_PASSWORD` remains `"Admin123!"`.
- CORS policies enforce strict origins, blocking arbitrary wildcard access.

---

## 7. Security Audit Checklist

| Security Control | Implementation | Verification Result |
|---|---|---|
| Bcrypt password hashing | Passlib / Bcrypt | **PASS** |
| JWT validation & expiration | PyJWT HS256 | **PASS** |
| Server-side token revocation | `jti` blacklist in DB | **PASS** |
| Public registration privilege lock | Forces `UserRole.USER` | **PASS** |
| Cross-user IDOR protection | `check_project_ownership` | **PASS** |
| Unauthenticated access lock | HTTP 401 on private projects | **PASS** |
| Path traversal prevention | Canonical path resolution | **PASS** |
| Sensitive data log sanitization | Passwords stripped from responses | **PASS** |
| Default credentials production gate | `validate_production_security` | **PASS** |
| Human approval for code repairs | Patch confirmation workflow | **PASS** |
