/**
 * BizForge AI — API service layer.
 * All backend calls go through this module.
 * Base URL is read from the VITE_API_BASE_URL environment variable.
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

/**
 * Generic fetch wrapper with error normalisation and JWT token injection.
 * @param {string} path  - Path relative to BASE_URL (e.g. "/health")
 * @param {RequestInit} [options]
 * @returns {Promise<{data: any, error: string|null, errorDetail: any}>}
 */
async function apiFetch(path, options = {}) {
  try {
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    const token = localStorage.getItem('bizforge_token');
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const response = await fetch(`${BASE_URL}${path}`, {
      ...options,
      headers,
    });

    if (response.status === 401 && !path.includes('/auth/login') && !path.includes('/auth/register')) {
      localStorage.removeItem('bizforge_token');
      localStorage.removeItem('bizforge_user');
      window.dispatchEvent(new CustomEvent('bizforge_auth_expired'));
    }

    if (!response.ok) {
      const text = await response.text();
      let errorDetail = null;
      let errorMsg = `HTTP ${response.status}: ${text}`;

      try {
        const jsonErr = JSON.parse(text);
        if (jsonErr.detail) {
          errorDetail = jsonErr.detail;
          if (typeof jsonErr.detail === 'string') {
            errorMsg = jsonErr.detail;
          } else if (typeof jsonErr.detail === 'object' && jsonErr.detail.message) {
            errorMsg = jsonErr.detail.message;
            if (jsonErr.detail.reason) {
              errorMsg += ` (${jsonErr.detail.reason})`;
            }
          }
        } else if (jsonErr.message) {
          errorMsg = jsonErr.message;
        }
      } catch {
        // use raw text
      }

      return { data: null, error: errorMsg, errorDetail };
    }

    const data = await response.json();
    return { data, error: null, errorDetail: null };
  } catch (err) {
    return {
      data: null,
      error: err.message ? `Connection error: ${err.message}` : 'Cannot reach the backend server. Make sure FastAPI is running on port 8000.',
      errorDetail: err.stack || null,
    };
  }
}

// ---------------------------------------------------------------------------
// Authentication & User Management (Phase 9)
// ---------------------------------------------------------------------------

/** POST /auth/login */
export async function loginUser(email, password) {
  const res = await apiFetch('/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  });
  if (res.data?.access_token) {
    localStorage.setItem('bizforge_token', res.data.access_token);
    localStorage.setItem('bizforge_user', JSON.stringify(res.data.user));
  }
  return res;
}

/** POST /auth/register */
export async function registerUser({ email, password, full_name, role }) {
  const res = await apiFetch('/auth/register', {
    method: 'POST',
    body: JSON.stringify({ email, password, full_name, role }),
  });
  if (res.data?.access_token) {
    localStorage.setItem('bizforge_token', res.data.access_token);
    localStorage.setItem('bizforge_user', JSON.stringify(res.data.user));
  }
  return res;
}

/** POST /auth/logout */
export async function logoutUser() {
  try {
    await apiFetch('/auth/logout', { method: 'POST' });
  } finally {
    localStorage.removeItem('bizforge_token');
    localStorage.removeItem('bizforge_user');
    window.dispatchEvent(new CustomEvent('bizforge_logout'));
  }
}

/** GET /auth/me */
export async function fetchCurrentUser() {
  return apiFetch('/auth/me');
}

/** PUT /auth/profile */
export async function updateUserProfile({ full_name, email }) {
  const res = await apiFetch('/auth/profile', {
    method: 'PUT',
    body: JSON.stringify({ full_name, email }),
  });
  if (res.data) {
    localStorage.setItem('bizforge_user', JSON.stringify(res.data));
  }
  return res;
}

/** POST /auth/change-password */
export async function changeUserPassword({ current_password, new_password }) {
  return apiFetch('/auth/change-password', {
    method: 'POST',
    body: JSON.stringify({ current_password, new_password }),
  });
}

/** GET /health/db */
export async function fetchDatabaseHealth() {
  return apiFetch('/health/db');
}

/** GET /users (Admin) */
export async function fetchUsersList() {
  return apiFetch('/users');
}

/** PUT /users/{id}/role (Admin) */
export async function updateUserRole(userId, role) {
  return apiFetch(`/users/${userId}/role`, {
    method: 'PUT',
    body: JSON.stringify({ role }),
  });
}

/** DELETE /users/{id} (Admin) */
export async function deleteUser(userId) {
  return apiFetch(`/users/${userId}`, {
    method: 'DELETE',
  });
}

// ---------------------------------------------------------------------------
// Health & Ollama endpoints (Phase 1)
// ---------------------------------------------------------------------------

/** GET /health */
export async function fetchHealth() {
  return apiFetch('/health');
}

/** GET /ai/status */
export async function fetchAiStatus() {
  return apiFetch('/ai/status');
}

/** GET /ai/models */
export async function fetchAiModels() {
  return apiFetch('/ai/models');
}

/** POST /ai/select-model */
export async function selectActiveModel(modelName) {
  return apiFetch('/ai/select-model', {
    method: 'POST',
    body: JSON.stringify({ model_name: modelName }),
  });
}

// ---------------------------------------------------------------------------
// Project Requirements & Architecture endpoints (Phase 2)
// ---------------------------------------------------------------------------

/**
 * POST /projects/analyze
 * Analyzes natural language business requirements using local Ollama LLM.
 */
export async function analyzeRequirements({ projectName, category, description, modelName }) {
  return apiFetch('/projects/analyze', {
    method: 'POST',
    body: JSON.stringify({
      project_name: projectName || undefined,
      category: category || 'General Business Software',
      description,
      model_name: modelName || undefined,
    }),
  });
}

/**
 * POST /projects/architecture
 * Generates technical architecture proposal from analyzed requirements.
 */
export async function generateArchitecture({ projectId, projectName, category, description, analysis, modelName }) {
  return apiFetch('/projects/architecture', {
    method: 'POST',
    body: JSON.stringify({
      project_id: projectId || undefined,
      project_name: projectName,
      category,
      description,
      analysis,
      model_name: modelName || undefined,
    }),
  });
}

/**
 * GET /projects
 * Lists all saved project plans, with optional search/filter params.
 */
export async function fetchProjects({ category, status, search } = {}) {
  const params = new URLSearchParams();
  if (category) params.set('category', category);
  if (status) params.set('status', status);
  if (search) params.set('search', search);
  const qs = params.toString();
  return apiFetch(`/projects${qs ? `?${qs}` : ''}`);
}

/**
 * GET /projects/stats
 * Returns aggregate statistics for the dashboard.
 */
export async function fetchProjectStats() {
  return apiFetch('/projects/stats');
}

/**
 * GET /projects/{projectId}
 * Retrieves a single project plan by ID.
 */
export async function fetchProject(projectId) {
  return apiFetch(`/projects/${projectId}`);
}

/**
 * PUT /projects/{projectId}
 * Updates project details, requirement analysis, or architecture proposal.
 */
export async function updateProject(projectId, updateData) {
  return apiFetch(`/projects/${projectId}`, {
    method: 'PUT',
    body: JSON.stringify(updateData),
  });
}

/**
 * POST /projects/{projectId}/approve
 * Explicitly approves a project plan and locks it for Phase 3 generation.
 */
export async function approveProject(projectId, notes = '') {
  return apiFetch(`/projects/${projectId}/approve`, {
    method: 'POST',
    body: JSON.stringify({ notes }),
  });
}

/**
 * DELETE /projects/{projectId}
 * Deletes a saved project plan.
 */
export async function deleteProject(projectId) {
  return apiFetch(`/projects/${projectId}`, {
    method: 'DELETE',
  });
}

// ---------------------------------------------------------------------------
// Software Generation endpoints (Phase 3)
// ---------------------------------------------------------------------------

/** POST /generation/start */
export async function startGeneration(projectId) {
  return apiFetch('/generation/start', {
    method: 'POST',
    body: JSON.stringify({ project_id: projectId }),
  });
}

/** GET /generation/{generationId}/status */
export async function getGenerationStatus(generationId) {
  return apiFetch(`/generation/${generationId}/status`);
}

/** GET /generation/{generationId}/logs */
export async function getGenerationLogs(generationId) {
  return apiFetch(`/generation/${generationId}/logs`);
}

/** GET /generation/{generationId}/files */
export async function getGenerationFiles(generationId) {
  return apiFetch(`/generation/${generationId}/files`);
}

/** POST /generation/{generationId}/retry */
export async function retryGeneration(generationId) {
  return apiFetch(`/generation/${generationId}/retry`, {
    method: 'POST',
  });
}

/** POST /generation/{generationId}/validate */
export async function validateGeneration(generationId) {
  return apiFetch(`/generation/${generationId}/validate`, {
    method: 'POST',
  });
}

/** POST /generation/{generationId}/launch */
export async function launchGeneratedApp(generationId, port = 8010) {
  return apiFetch(`/generation/${generationId}/launch`, {
    method: 'POST',
    body: JSON.stringify({ port }),
  });
}

/** POST /generation/{generationId}/stop */
export async function stopGeneratedApp(generationId) {
  return apiFetch(`/generation/${generationId}/stop`, {
    method: 'POST',
  });
}

/** POST /generation/{generationId}/restart */
export async function restartGeneratedApp(generationId) {
  return apiFetch(`/generation/${generationId}/restart`, {
    method: 'POST',
  });
}

/** GET /generation/{generationId}/app-status */
export async function getGeneratedAppStatus(generationId) {
  return apiFetch(`/generation/${generationId}/app-status`);
}

/** GET /generated-projects */
export async function fetchGeneratedProjects() {
  return apiFetch('/generated-projects');
}

/** GET /generated-projects/{slug} */
export async function fetchGeneratedProjectDetails(slug) {
  return apiFetch(`/generated-projects/${slug}`);
}

/** GET /generated-projects/{slug}/file?path=... */
export async function fetchGeneratedFileContent(slug, filePath) {
  return apiFetch(`/generated-projects/${slug}/file?path=${encodeURIComponent(filePath)}`);
}

/** Helper to get ZIP download URL */
export function getZipDownloadUrl(slug) {
  return `${BASE_URL}/generated-projects/${slug}/download`;
}

// ---------------------------------------------------------------------------
// Phase 8 Error Detection, Auto-Fix, Logs & Launcher
// ---------------------------------------------------------------------------

/** GET /phase8/{slug}/validate */
export async function validateProject(slug) {
  return apiFetch(`/phase8/${slug}/validate`);
}

/** GET /phase8/{slug}/errors */
export async function fetchProjectErrors(slug) {
  return apiFetch(`/phase8/${slug}/errors`);
}

/** GET /phase8/{slug}/dependencies */
export async function fetchProjectDependencies(slug) {
  return apiFetch(`/phase8/${slug}/dependencies`);
}

/** POST /phase8/{slug}/autofix */
export async function runAutoFix(slug, requireApproval = true) {
  return apiFetch(`/phase8/${slug}/autofix`, {
    method: 'POST',
    body: JSON.stringify({ require_approval: requireApproval }),
  });
}

/** POST /phase8/{slug}/apply-patch */
export async function applyPatch(slug, patch) {
  return apiFetch(`/phase8/${slug}/apply-patch`, {
    method: 'POST',
    body: JSON.stringify({ patch }),
  });
}

/** GET /phase8/{slug}/repair-history */
export async function fetchRepairHistory(slug) {
  return apiFetch(`/phase8/${slug}/repair-history`);
}

/** GET /phase8/{slug}/logs/{logType} */
export async function fetchProjectLog(slug, logType, lines = 300) {
  return apiFetch(`/phase8/${slug}/logs/${logType}?lines=${lines}`);
}

/** GET /phase8/{slug}/detailed-status */
export async function fetchDetailedStatus(slug) {
  return apiFetch(`/phase8/${slug}/detailed-status`);
}

/** POST /phase8/{slug}/launch-validated */
export async function launchValidated(slug, port = 8010) {
  return apiFetch(`/phase8/${slug}/launch-validated`, {
    method: 'POST',
    body: JSON.stringify({ port, auto_install_deps: true }),
  });
}


