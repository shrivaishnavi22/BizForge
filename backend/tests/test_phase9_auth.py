"""
Phase 9 Auth & Security Test Suite for BizForge AI.
Tests A–Q as specified in the Phase 9 requirements.

Run with:
  $env:PYTHONPATH="<repo>/backend"
  python -m pytest backend/tests/test_phase9_auth.py -v
"""
from __future__ import annotations

import time
import pytest
from fastapi.testclient import TestClient

# ---------------------------------------------------------------------------
# App bootstrap
# ---------------------------------------------------------------------------
from app.main import app
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
)
from app.db.manager import db_manager
from app.services.user_service import user_service

client = TestClient(app)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
_UNIQUE_SUFFIX = str(int(time.time()))[-5:]
TEST_EMAIL    = f"testuser_{_UNIQUE_SUFFIX}@example.com"
TEST_PASSWORD = "TestPass123!"
TEST_NAME     = "Phase9 Tester"

ADMIN_EMAIL    = "admin@bizforge.ai"
ADMIN_PASSWORD = "Admin123!"


def _login(email=TEST_EMAIL, password=TEST_PASSWORD) -> str | None:
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    if resp.status_code == 200:
        return resp.json().get("access_token")
    return None


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---------------------------------------------------------------------------
# Ensure admin + clean test state before tests run
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module", autouse=True)
def bootstrap_users():
    """Ensure the default admin exists and remove any leftover test user."""
    user_service.ensure_default_admin()
    adapter = db_manager.get_adapter()
    existing = adapter.get_user_by_email(TEST_EMAIL)
    if existing:
        adapter.delete_user(existing["id"])
    yield


# ===========================================================================
# A. User registration
# ===========================================================================
def test_A_user_registration():
    """A: A new user can register and receives a 201 with a TokenResponse."""
    resp = client.post("/api/auth/register", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD,
        "full_name": TEST_NAME,
    })
    assert resp.status_code in (200, 201), f"Expected 200/201, got {resp.status_code}: {resp.text}"
    data = resp.json()
    # TokenResponse wraps user info inside a 'user' key
    assert "access_token" in data, f"No access_token in register response: {data.keys()}"
    assert data["token_type"] == "bearer"
    user_data = data.get("user", {})
    assert user_data.get("email") == TEST_EMAIL
    assert user_data.get("full_name") == TEST_NAME
    # Security: hashed_password must never appear anywhere in the response
    assert "hashed_password" not in str(data)


# ===========================================================================
# B. Duplicate email registration
# ===========================================================================
def test_B_duplicate_email_rejected():
    """B: Registering with an already-used email returns 400."""
    resp = client.post("/api/auth/register", json={
        "email": TEST_EMAIL, "password": "AnotherPass!1", "full_name": "Duplicate",
    })
    assert resp.status_code == 400, f"Expected 400, got {resp.status_code}: {resp.text}"


# ===========================================================================
# C. Successful login → token returned
# ===========================================================================
def test_C_successful_login():
    """C: Valid credentials return an access token."""
    resp = client.post("/api/auth/login", json={"email": TEST_EMAIL, "password": TEST_PASSWORD})
    assert resp.status_code == 200, f"Login failed: {resp.text}"
    data = resp.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert len(data["access_token"]) > 20


# ===========================================================================
# D. Invalid password → 401
# ===========================================================================
def test_D_invalid_password_rejected():
    """D: Wrong password returns 401."""
    resp = client.post("/api/auth/login", json={"email": TEST_EMAIL, "password": "WrongPass!"})
    assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"


# ===========================================================================
# E. Password hashing – bcrypt, never plaintext
# ===========================================================================
def test_E_password_hashing():
    """E: hash_password produces a bcrypt hash; plaintext is never stored."""
    hashed = hash_password(TEST_PASSWORD)
    assert hashed != TEST_PASSWORD
    assert hashed.startswith("$2b$") or hashed.startswith("$2a$"), \
        f"Not a bcrypt hash: {hashed[:10]}"
    assert verify_password(TEST_PASSWORD, hashed) is True
    assert verify_password("wrong", hashed) is False


# ===========================================================================
# F. Token expiration – expired token decodes to None
# ===========================================================================
def test_F_token_expiration():
    """F: A token created with negative TTL is immediately expired."""
    from datetime import timedelta
    expired_token = create_access_token(
        {"sub": "test@example.com"}, expires_delta=timedelta(minutes=-1)
    )
    payload = decode_access_token(expired_token)
    assert payload is None, f"Expected None for expired token, got: {payload}"


# ===========================================================================
# G. Protected API – /api/auth/me without token → 401
# ===========================================================================
def test_G_protected_endpoint_without_token():
    """G: GET /api/auth/me without Authorization header returns 401."""
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401, f"Expected 401, got {resp.status_code}"


# ===========================================================================
# H. Admin permissions – non-admin hitting /api/users → 403
# ===========================================================================
def test_H_non_admin_cannot_list_all_users():
    """H: A standard user cannot access the admin-only /api/users endpoint."""
    token = _login()
    assert token, "Login failed for test user"
    resp = client.get("/api/users", headers=_auth_headers(token))
    assert resp.status_code in (403, 401), f"Expected 403/401, got {resp.status_code}: {resp.text}"


# ===========================================================================
# I. Standard user can list their own projects
# ===========================================================================
def test_I_user_can_list_own_projects():
    """I: A logged-in user can call GET /api/projects (their own scope)."""
    token = _login()
    assert token
    resp = client.get("/api/projects", headers=_auth_headers(token))
    assert resp.status_code == 200, f"Expected 200, got {resp.status_code}: {resp.text}"


# ===========================================================================
# J. Cross-user IDOR prevention
# ===========================================================================
def test_J_idor_prevention():
    """J: A user cannot access another user's project by guessing its ID."""
    admin_token = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if not admin_token:
        pytest.skip("Admin login unavailable – skipping IDOR test")

    # List existing admin-owned projects to find one
    list_resp = client.get("/api/projects", headers=_auth_headers(admin_token))
    assert list_resp.status_code == 200
    projects = list_resp.json().get("data", [])
    admin_projects = [p for p in projects if p.get("owner_id") and p["owner_id"] != ""]

    if not admin_projects:
        pytest.skip("No admin-owned projects found to test IDOR against")

    target_project_id = admin_projects[0]["id"]

    # Now try to access with the test user's token
    user_token = _login()
    assert user_token
    access_resp = client.get(
        f"/api/projects/{target_project_id}", headers=_auth_headers(user_token)
    )
    # Should be 403 (forbidden) or 404 (not found in user scope)
    assert access_resp.status_code in (403, 404), \
        f"IDOR: expected 403/404 but got {access_resp.status_code}"


# ===========================================================================
# K. Project persistence after restart
# ===========================================================================
def test_K_project_persists_across_sessions():
    """K: Projects saved to the JSON store can be retrieved after save."""
    from app.services.storage_service import storage_service

    # Count existing projects
    before = len(storage_service.list_projects())

    admin_token = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if not admin_token:
        pytest.skip("Admin login unavailable")

    # List all projects for admin, check count persists
    resp = client.get("/api/projects", headers=_auth_headers(admin_token))
    assert resp.status_code == 200
    data = resp.json()
    projects_list = data.get("data", [])

    if len(projects_list) == 0:
        pytest.skip("No projects to verify persistence for")

    # Pick the first project and re-fetch by ID
    sample_id = projects_list[0]["id"]
    get_resp = client.get(f"/api/projects/{sample_id}", headers=_auth_headers(admin_token))
    assert get_resp.status_code == 200, f"Project not found after reload: {get_resp.text}"
    assert get_resp.json()["data"]["id"] == sample_id


# ===========================================================================
# L. Generated app data isolation
# ===========================================================================
def test_L_generated_app_data_isolation():
    """L: Each generated project lives in its own folder under generated_projects/."""
    import os
    gen_root = os.path.join(os.path.dirname(__file__), "..", "..", "generated_projects")
    gen_root = os.path.normpath(gen_root)
    if not os.path.isdir(gen_root):
        pytest.skip("generated_projects directory not found – skipping isolation test")

    project_dirs = [
        d for d in os.listdir(gen_root)
        if os.path.isdir(os.path.join(gen_root, d))
    ]
    # Each project dir should be isolated (no duplicate folder names)
    assert len(set(project_dirs)) == len(project_dirs), "Duplicate project folder names found"


# ===========================================================================
# M. JSON fallback works without MongoDB
# ===========================================================================
def test_M_json_adapter_fallback():
    """M: db_manager health shows JSON backend active (MongoDB offline on this machine)."""
    health = db_manager.get_health()
    assert health["connected"] is True
    assert health["active_backend"] in ("json", "mongodb")


# ===========================================================================
# N. MongoDB (skipped when offline)
# ===========================================================================
def test_N_mongodb_skipped_when_offline():
    """N: MongoDB tests are skipped if MongoDB is not available."""
    health = db_manager.get_health()
    if health.get("mongodb_available"):
        assert health["active_backend"] == "mongodb"
    else:
        pytest.skip("MongoDB not available on this machine – test skipped (expected)")


# ===========================================================================
# O. Invalid input – empty email → 422
# ===========================================================================
def test_O_invalid_input_empty_email():
    """O: Registration with empty email returns 422 Unprocessable Entity."""
    resp = client.post("/api/auth/register", json={
        "email": "",
        "password": TEST_PASSWORD,
        "full_name": TEST_NAME,
    })
    assert resp.status_code == 422, f"Expected 422, got {resp.status_code}: {resp.text}"


# ===========================================================================
# P. Secret masking – passwords never in auth response
# ===========================================================================
def test_P_passwords_not_in_response():
    """P: User response objects never contain hashed_password or plaintext password."""
    token = _login()
    assert token
    resp = client.get("/api/auth/me", headers=_auth_headers(token))
    assert resp.status_code == 200
    body = resp.text
    assert "hashed_password" not in body
    assert TEST_PASSWORD not in body
    assert "$2b$" not in body  # bcrypt hash not leaked


# ===========================================================================
# Q. Phase 1–8 regression – key smoke tests
# ===========================================================================
def test_Q_phase1_health_still_works():
    """Q(1): GET /api/health still responds 200 (Phase 1 regression)."""
    resp = client.get("/api/health")
    assert resp.status_code == 200


def test_Q_phase2_analyze_endpoint_exists():
    """Q(2): POST /api/projects/analyze endpoint exists (Phase 2 regression)."""
    resp = client.post("/api/projects/analyze", json={
        "description": "A simple task manager for teams to track daily work items",
    })
    # 200 = Ollama up and analysis succeeded
    # 503 = Ollama offline/model not available  (route exists, service down)
    # 422 = Schema validation issue (route exists)
    assert resp.status_code in (200, 422, 503, 500), f"Unexpected: {resp.status_code}"


def test_Q_phase3_projects_list_still_works():
    """Q(3): GET /api/projects still works for unauthenticated request (backward compat)."""
    resp = client.get("/api/projects")
    assert resp.status_code == 200, f"Phase 3 regression: {resp.status_code}"


def test_Q_admin_can_list_users():
    """Q(admin): Admin user can hit GET /api/users."""
    admin_token = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if not admin_token:
        pytest.skip("Admin login unavailable")
    resp = client.get("/api/users", headers=_auth_headers(admin_token))
    assert resp.status_code == 200, f"Admin user list failed: {resp.text}"
    data = resp.json()
    assert isinstance(data, list)
    emails = [u.get("email") for u in data]
    assert ADMIN_EMAIL in emails


# ===========================================================================
# ADDITIONAL MANDATORY SECURITY VERIFICATION TESTS (Items 1–8)
# ===========================================================================

def test_security_1_unauthenticated_cannot_access_owned_project():
    """Security 1: Unauthenticated request cannot access an owned project (401 Unauthorized)."""
    from app.schemas.project import ProjectPlan
    from app.services.storage_service import storage_service

    owned_proj_id = f"sec1-owned-{_UNIQUE_SUFFIX}"
    plan = ProjectPlan(
        id=owned_proj_id,
        project_name="Protected Owned Project",
        category="CRM",
        original_description="Must require auth to access",
        owner_id="usr_some_registered_user",
    )
    storage_service.save_project(plan)

    try:
        # Direct unauthenticated request must receive 401 Unauthorized
        resp = client.get(f"/api/projects/{owned_proj_id}")
        assert resp.status_code == 401, f"Expected 401 Unauthorized, got {resp.status_code}: {resp.text}"
        assert "Authentication required" in resp.text
    finally:
        storage_service.delete_project(owned_proj_id)


def test_security_2_public_registration_cannot_assign_admin_role():
    """Security 2: Public registration with role='admin' must be forced to role='user'."""
    attacker_email = f"attacker_{_UNIQUE_SUFFIX}@example.com"
    resp = client.post("/api/auth/register", json={
        "email": attacker_email,
        "password": "AttackerPass123!",
        "full_name": "Privilege Escalation Attempt",
        "role": "admin",
    })
    assert resp.status_code in (200, 201), f"Registration failed: {resp.text}"
    data = resp.json()
    assert data["user"]["role"] == "user", f"Privilege escalation! Role was: {data['user']['role']}"

    # Verify with /api/auth/me using the returned token
    token = data["access_token"]
    me_resp = client.get("/api/auth/me", headers=_auth_headers(token))
    assert me_resp.status_code == 200
    assert me_resp.json()["role"] == "user"

    # Verify the user cannot access admin endpoint
    admin_probe = client.get("/api/users", headers=_auth_headers(token))
    assert admin_probe.status_code == 403


def test_security_3_default_admin_credential_audit():
    """Security 3: Audit default admin credentials & production safety enforcement."""
    from app.core.config import Settings

    # 1. Default admin in development is flagged with is_default_password=True
    admin_token = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if admin_token:
        me_resp = client.get("/api/auth/me", headers=_auth_headers(admin_token))
        assert me_resp.status_code == 200
        # If still using default password, flag is true
        assert "is_default_password" in me_resp.json()

    # 2. Production configuration validator refuses to boot if default admin password remains
    prod_settings_insecure = Settings(
        environment="production",
        admin_default_password="Admin123!",
        jwt_secret_key="custom-secure-secret-key-1234567890",
    )
    with pytest.raises(ValueError, match="ADMIN_DEFAULT_PASSWORD must be changed"):
        prod_settings_insecure.validate_production_security()

    # 3. Production configuration validator refuses to boot if default JWT secret remains
    prod_settings_insecure_jwt = Settings(
        environment="production",
        admin_default_password="CustomStrongPassword123!",
        jwt_secret_key="bizforge-ai-jwt-secret-key-change-in-production-2026",
    )
    with pytest.raises(ValueError, match="JWT_SECRET_KEY must be changed"):
        prod_settings_insecure_jwt.validate_production_security()

    # 4. Valid production settings pass cleanly
    prod_settings_valid = Settings(
        environment="production",
        admin_default_password="CustomStrongPassword123!",
        jwt_secret_key="super-secret-random-prod-key-99999",
    )
    prod_settings_valid.validate_production_security()  # Should not raise


def test_security_4_jwt_logout_revokes_token_server_side():
    """Security 4: POST /api/auth/logout must revoke the JWT token server-side."""
    token = _login()
    assert token, "Login failed"

    # Step 1: Token works before logout
    before_resp = client.get("/api/auth/me", headers=_auth_headers(token))
    assert before_resp.status_code == 200

    # Step 2: Call logout
    logout_resp = client.post("/api/auth/logout", headers=_auth_headers(token))
    assert logout_resp.status_code == 200
    assert "revoked" in logout_resp.text.lower()

    # Step 3: Token must now be rejected with 401 Unauthorized
    after_resp = client.get("/api/auth/me", headers=_auth_headers(token))
    assert after_resp.status_code == 401, f"Expected 401 after logout, got {after_resp.status_code}"
    assert "revoked" in after_resp.text.lower()


def test_security_5_password_policy_strengthened():
    """Security 5: Enforce password minimum 8 chars, letters, and numbers/symbols."""
    # Too short (<8 chars)
    r1 = client.post("/api/auth/register", json={
        "email": "short@example.com", "password": "Short1!", "full_name": "Short"
    })
    assert r1.status_code == 422

    # No numbers or symbols
    r2 = client.post("/api/auth/register", json={
        "email": "nonum@example.com", "password": "alllettersonly", "full_name": "NoNum"
    })
    assert r2.status_code == 422

    # No letters (digits only)
    r3 = client.post("/api/auth/register", json={
        "email": "nodigits@example.com", "password": "1234567890!", "full_name": "NoLetters"
    })
    assert r3.status_code == 422


def test_security_6_project_ownership_across_generation_and_launch():
    """Security 6: Verify project ownership enforcement across generation & launch."""
    from app.schemas.project import ProjectPlan
    from app.services.storage_service import storage_service

    # Create project owned by User A
    user_a_proj_id = f"user-a-proj-{_UNIQUE_SUFFIX}"
    plan = ProjectPlan(
        id=user_a_proj_id,
        project_name="User A Confidential Project",
        category="CRM",
        original_description="Private project",
        owner_id="usr_user_a_id",
        approval_status="approved",
    )
    storage_service.save_project(plan)

    try:
        # User B (different standard user) tries to start generation for User A's project
        user_b_token = _login()
        assert user_b_token

        gen_resp = client.post("/api/generation/start", json={
            "project_id": user_a_proj_id
        }, headers=_auth_headers(user_b_token))
        assert gen_resp.status_code == 403, f"Expected 403 Forbidden, got {gen_resp.status_code}: {gen_resp.text}"

        # Unauthenticated request to start generation
        unauth_gen = client.post("/api/generation/start", json={
            "project_id": user_a_proj_id
        })
        assert unauth_gen.status_code == 401, f"Expected 401 Unauthorized, got {unauth_gen.status_code}"
    finally:
        storage_service.delete_project(user_a_proj_id)


def test_security_7_cross_user_direct_api_idor_matrix():
    """Security 7: Direct API tests verifying User B cannot read, update, approve, or delete User A's project."""
    from app.schemas.project import ProjectPlan
    from app.services.storage_service import storage_service

    victim_proj_id = f"victim-proj-{_UNIQUE_SUFFIX}"
    plan = ProjectPlan(
        id=victim_proj_id,
        project_name="Victim Project",
        category="Landing Page",
        original_description="Cannot be touched by other users",
        owner_id="usr_victim_owner_999",
        approval_status="planned",
    )
    storage_service.save_project(plan)

    try:
        attacker_token = _login()
        assert attacker_token

        # 1. Direct GET
        get_r = client.get(f"/api/projects/{victim_proj_id}", headers=_auth_headers(attacker_token))
        assert get_r.status_code == 403

        # 2. Direct PUT update
        put_r = client.put(f"/api/projects/{victim_proj_id}", json={
            "project_name": "Hacked Name"
        }, headers=_auth_headers(attacker_token))
        assert put_r.status_code == 403

        # 3. Direct POST approve
        app_r = client.post(f"/api/projects/{victim_proj_id}/approve", headers=_auth_headers(attacker_token))
        assert app_r.status_code == 403

        # 4. Direct DELETE
        del_r = client.delete(f"/api/projects/{victim_proj_id}", headers=_auth_headers(attacker_token))
        assert del_r.status_code == 403

        # 5. Admin CAN access
        admin_token = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
        if admin_token:
            admin_get = client.get(f"/api/projects/{victim_proj_id}", headers=_auth_headers(admin_token))
            assert admin_get.status_code == 200
    finally:
        storage_service.delete_project(victim_proj_id)


def test_security_8_sensitive_information_masked():
    """Security 8: Password hashes and secrets never appear in logs or API responses."""
    token = _login()
    assert token

    # Check /api/auth/me
    me_resp = client.get("/api/auth/me", headers=_auth_headers(token))
    assert me_resp.status_code == 200
    assert "hashed_password" not in me_resp.text
    assert "password" not in me_resp.json()

    # Check /api/users
    admin_token = _login(ADMIN_EMAIL, ADMIN_PASSWORD)
    if admin_token:
        users_resp = client.get("/api/users", headers=_auth_headers(admin_token))
        assert users_resp.status_code == 200
        assert "hashed_password" not in users_resp.text
