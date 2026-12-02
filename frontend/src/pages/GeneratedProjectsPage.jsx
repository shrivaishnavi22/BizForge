/**
 * GeneratedProjectsPage — Phase 8 Enhanced
 * Browse generated applications, inspect source files, launch validated processes,
 * manage runtime logs, detect static/runtime errors, and execute safe auto-fixes with human approval.
 */
import { useState, useEffect } from 'react';
import {
  fetchGeneratedProjects,
  getZipDownloadUrl,
  launchValidated,
  stopGeneratedApp,
  restartGeneratedApp,
  getGeneratedAppStatus,
  fetchDetailedStatus,
  validateProject,
  fetchProjectErrors,
  runAutoFix,
  applyPatch,
  fetchRepairHistory,
  fetchProjectLog,
} from '../services/api';

export function GeneratedProjectsPage({ onInspectProject, onNewProject }) {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [detailedStatuses, setDetailedStatuses] = useState({}); // slug -> DetailedAppStatus
  const [actionLoading, setActionLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [successMsg, setSuccessMsg] = useState(null);

  // Modals state
  const [activeLogModal, setActiveLogModal] = useState(null); // { slug, type, content, loading }
  const [activeFixModal, setActiveFixModal] = useState(null); // { slug, errors, proposals, history, step, loading }

  useEffect(() => {
    let isMounted = true;
    async function load() {
      const res = await fetchGeneratedProjects();
      if (!isMounted) return;
      setLoading(false);
      if (res.data?.data) {
        setProjects(res.data.data);
        res.data.data.forEach(async (p) => {
          const detailRes = await fetchDetailedStatus(p.slug);
          if (detailRes.data?.data && isMounted) {
            setDetailedStatuses((prev) => ({ ...prev, [p.slug]: detailRes.data.data }));
          }
        });
      }
    }
    load();
    return () => {
      isMounted = false;
    };
  }, []);

  async function refreshProjectStatus(slug) {
    const res = await fetchDetailedStatus(slug);
    if (res.data?.data) {
      setDetailedStatuses((prev) => ({ ...prev, [slug]: res.data.data }));
    }
  }

  // Launch with validation
  async function handleLaunch(slug) {
    setActionLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);
    const res = await launchValidated(slug, 8010);
    setActionLoading(false);
    if (res.error) {
      setErrorMsg(`Failed to launch application '${slug}': ${res.error}`);
    } else {
      setSuccessMsg(`Application '${slug}' launch initiated.`);
    }
    await refreshProjectStatus(slug);
    setTimeout(() => refreshProjectStatus(slug), 1500);
  }

  async function handleStop(slug) {
    setActionLoading(true);
    setErrorMsg(null);
    const res = await stopGeneratedApp(slug);
    setActionLoading(false);
    if (res.error) {
      setErrorMsg(`Failed to stop application: ${res.error}`);
    }
    await refreshProjectStatus(slug);
  }

  async function handleRestart(slug) {
    setActionLoading(true);
    setErrorMsg(null);
    const res = await restartGeneratedApp(slug);
    setActionLoading(false);
    if (res.error) {
      setErrorMsg(`Failed to restart application: ${res.error}`);
    }
    await refreshProjectStatus(slug);
    setTimeout(() => refreshProjectStatus(slug), 2000);
  }

  // Validate Project
  async function handleValidate(slug) {
    setActionLoading(true);
    setErrorMsg(null);
    const res = await validateProject(slug);
    setActionLoading(false);
    if (res.error) {
      setErrorMsg(`Validation error: ${res.error}`);
      return;
    }
    await refreshProjectStatus(slug);
    const valData = res.data?.data;
    if (valData?.is_valid) {
      setSuccessMsg(`Validation passed: 0 critical issues in '${slug}'.`);
    } else {
      setErrorMsg(`Validation found ${valData?.critical_errors || 0} issues in '${slug}'. Click 'Fix Errors' to inspect.`);
    }
  }

  // Open Log Modal
  async function openLogModal(slug, logType = 'backend') {
    setActiveLogModal({ slug, type: logType, content: 'Loading log...', loading: true });
    const res = await fetchProjectLog(slug, logType, 200);
    const content = res.data?.data?.content || res.error || 'No log data available.';
    setActiveLogModal({ slug, type: logType, content, loading: false });
  }

  async function switchLogTab(logType) {
    if (!activeLogModal) return;
    const slug = activeLogModal.slug;
    setActiveLogModal((prev) => ({ ...prev, type: logType, loading: true }));
    const res = await fetchProjectLog(slug, logType, 200);
    const content = res.data?.data?.content || res.error || 'No log data available.';
    setActiveLogModal({ slug, type: logType, content, loading: false });
  }

  // Open Fix Modal
  async function openFixModal(slug) {
    setActiveFixModal({ slug, errors: [], proposals: [], history: [], loading: true });
    const [errRes, histRes] = await Promise.all([
      fetchProjectErrors(slug),
      fetchRepairHistory(slug),
    ]);

    const errors = errRes.data?.data?.errors || [];
    const history = histRes.data?.data?.repairs || [];
    setActiveFixModal({ slug, errors, proposals: [], history, loading: false });
  }

  // Trigger Auto-Fix pipeline
  async function handleRunAutoFix(slug) {
    if (!activeFixModal) return;
    setActiveFixModal((prev) => ({ ...prev, loading: true }));
    const res = await runAutoFix(slug, true); // requireApproval=true
    if (res.error) {
      setErrorMsg(`Auto-fix pipeline failed: ${res.error}`);
      setActiveFixModal((prev) => ({ ...prev, loading: false }));
      return;
    }

    const data = res.data?.data;
    const proposals = data?.proposals || [];
    const [errRes, histRes] = await Promise.all([
      fetchProjectErrors(slug),
      fetchRepairHistory(slug),
    ]);

    setActiveFixModal({
      slug,
      errors: errRes.data?.data?.errors || [],
      proposals,
      history: histRes.data?.data?.repairs || [],
      loading: false,
    });
    await refreshProjectStatus(slug);
  }

  // Apply User-Approved Patch
  async function handleApplyPatch(slug, patch) {
    if (!activeFixModal) return;
    setActiveFixModal((prev) => ({ ...prev, loading: true }));
    const res = await applyPatch(slug, patch);
    if (res.error) {
      setErrorMsg(`Patch application failed: ${res.error}`);
    } else {
      setSuccessMsg(`Patch applied successfully! Revalidation executed.`);
    }

    // Refresh state in modal
    const [errRes, histRes] = await Promise.all([
      fetchProjectErrors(slug),
      fetchRepairHistory(slug),
    ]);
    const remainingProposals = activeFixModal.proposals.filter((p) => p.patch_id !== patch.patch_id);
    setActiveFixModal({
      slug,
      errors: errRes.data?.data?.errors || [],
      proposals: remainingProposals,
      history: histRes.data?.data?.repairs || [],
      loading: false,
    });
    await refreshProjectStatus(slug);
  }

  // Reject Patch
  function handleRejectPatch(patchId) {
    if (!activeFixModal) return;
    setActiveFixModal((prev) => ({
      ...prev,
      proposals: prev.proposals.filter((p) => p.patch_id !== patchId),
    }));
  }

  return (
    <div className="max-w-6xl mx-auto flex flex-col gap-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-edge pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider bg-purple-950/40 text-purple-300 border border-purple-800/50">
              Autonomous Software Factory
            </span>
            <span className="text-xs px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider bg-gold/15 text-gold-light border border-edge">
              Phase 8 Active
            </span>
          </div>
          <h1 className="text-2xl font-bold text-fg mt-1">Generated Software Applications</h1>
          <p className="text-xs text-muted mt-0.5">
            Local execution environment with autonomous error detection, safe auto-fixing, dependency management, and health monitoring.
          </p>
        </div>

        <button
          onClick={onNewProject}
          className="px-4 py-2 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold flex items-center gap-1.5 shadow-xs"
        >
          <span>+ Create New Software</span>
        </button>
      </div>

      {/* Notifications */}
      {errorMsg && (
        <div className="bg-rose-950/40 border border-rose-800/60 text-rose-300 px-4 py-3 rounded-lg flex items-center justify-between text-xs">
          <span>{errorMsg}</span>
          <button onClick={() => setErrorMsg(null)} className="text-rose-400 hover:text-rose-200 font-bold ml-2">
            ✕
          </button>
        </div>
      )}

      {successMsg && (
        <div className="bg-emerald-950/40 border border-emerald-800/60 text-emerald-300 px-4 py-3 rounded-lg flex items-center justify-between text-xs">
          <span>{successMsg}</span>
          <button onClick={() => setSuccessMsg(null)} className="text-emerald-400 hover:text-emerald-200 font-bold ml-2">
            ✕
          </button>
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div className="p-12 text-center bg-card rounded-xl border border-edge">
          <div className="w-6 h-6 border-2 border-gold border-t-transparent rounded-full animate-spin mx-auto mb-2" />
          <p className="text-xs text-muted">Scanning generated workspace and process states...</p>
        </div>
      )}

      {/* Empty State */}
      {!loading && projects.length === 0 && (
        <div className="p-12 text-center bg-card rounded-xl border border-edge">
          <div className="w-12 h-12 rounded-full bg-surface flex items-center justify-center mx-auto mb-3">
            <svg className="w-6 h-6 text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
          </div>
          <h3 className="text-base font-semibold text-fg">No generated software applications yet</h3>
          <p className="text-xs text-muted mt-1 max-w-sm mx-auto">
            Once you approve a software architecture plan, generate software to build the runnable codebase.
          </p>
          <button
            onClick={onNewProject}
            className="mt-4 px-4 py-2 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold inline-flex items-center gap-1.5"
          >
            <span>Start Requirements Plan</span>
          </button>
        </div>
      )}

      {/* Projects Grid */}
      {!loading && projects.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {projects.map((p) => {
            const statusInfo = detailedStatuses[p.slug];
            const isRunning = statusInfo?.running && statusInfo?.healthy;
            const statusLabel = statusInfo?.status_label || (isRunning ? 'running' : 'stopped');
            const errorsCount = statusInfo?.errors_count ?? 0;

            // Status label badge styling
            let badgeBg = 'bg-surface text-muted border-edge';
            if (statusLabel === 'running') badgeBg = 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60';
            else if (statusLabel === 'starting') badgeBg = 'bg-gold/10 text-gold-light border-edge';
            else if (statusLabel === 'installing_deps') badgeBg = 'bg-blue-950/40 text-blue-300 border-blue-800/60';
            else if (statusLabel === 'validating') badgeBg = 'bg-amber-950/40 text-amber-300 border-amber-800/50';
            else if (statusLabel === 'failed') badgeBg = 'bg-rose-950/40 text-rose-300 border-rose-800/60';

            return (
              <div
                key={p.slug}
                className="bg-card p-5 rounded-xl border border-edge shadow-xs flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <span className={`text-[10px] px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider border ${badgeBg}`}>
                      ● {statusLabel.replace('_', ' ')}
                    </span>
                    <span className="text-xs text-muted font-mono">{p.file_count} files</span>
                  </div>

                  <h3 className="text-base font-bold text-fg">{p.name}</h3>
                  <p className="text-xs text-muted mt-0.5 font-mono truncate">
                    generated_projects/{p.slug}/
                  </p>

                  {/* Ports and health details */}
                  <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
                    <span className="px-2 py-0.5 bg-surface text-fg rounded border border-edge">
                      Backend: {statusInfo?.backend_port ? `:${statusInfo.backend_port}` : 'None'}
                    </span>
                    <span className="px-2 py-0.5 bg-surface text-fg rounded border border-edge">
                      Frontend: {statusInfo?.frontend_port ? `:${statusInfo.frontend_port}` : 'None'}
                    </span>
                    <span className={`px-2 py-0.5 rounded border ${errorsCount > 0 ? 'bg-amber-950/40 text-amber-300 border-amber-800/50 font-semibold' : 'bg-surface text-muted border-edge'}`}>
                      {errorsCount > 0 ? `⚠️ ${errorsCount} Issues Detected` : '✓ Validated Clean'}
                    </span>
                  </div>
                </div>

                <div className="mt-5 pt-3 border-t border-edge flex flex-col gap-3">
                  {/* Links if running */}
                  <div className="flex items-center justify-between text-xs">
                    {isRunning ? (
                      <div className="flex items-center gap-3">
                        {statusInfo?.frontend_url && (
                          <a
                            href={statusInfo.frontend_url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-emerald-400 hover:text-emerald-300 font-bold flex items-center gap-1"
                          >
                            App UI ↗
                          </a>
                        )}
                        {statusInfo?.backend_url && (
                          <a
                            href={`${statusInfo.backend_url}/docs`}
                            target="_blank"
                            rel="noreferrer"
                            className="text-muted hover:text-fg font-medium"
                          >
                            API Docs ↗
                          </a>
                        )}
                      </div>
                    ) : (
                      <span className="text-muted">Offline / Ready</span>
                    )}

                    {/* Secondary Actions: Validate, View Logs, Fix */}
                    <div className="flex items-center gap-1.5">
                      <button
                        onClick={() => handleValidate(p.slug)}
                        disabled={actionLoading}
                        className="px-2.5 py-1 bg-surface hover:bg-edge text-fg text-[11px] font-medium rounded"
                        title="Run AST syntax and dependency audit"
                      >
                        Validate
                      </button>
                      <button
                        onClick={() => openLogModal(p.slug, 'backend')}
                        className="px-2.5 py-1 bg-surface hover:bg-edge text-fg text-[11px] font-medium rounded"
                        title="View sanitized runtime and execution logs"
                      >
                        Logs
                      </button>
                      <button
                        onClick={() => openFixModal(p.slug)}
                        className={`px-2.5 py-1 text-[11px] font-medium rounded ${
                          errorsCount > 0
                            ? 'bg-amber-950/40 hover:bg-amber-900/50 text-amber-300 font-bold border border-amber-800/50'
                            : 'bg-surface hover:bg-edge text-fg'
                        }`}
                        title="Autonomous error detection and repair workflow"
                      >
                        Fix Errors
                      </button>
                    </div>
                  </div>

                  {/* Primary Actions: Run, Stop, Restart, View Code, ZIP */}
                  <div className="flex items-center justify-end gap-2 pt-1 border-t border-edge">
                    {isRunning ? (
                      <>
                        <button
                          onClick={() => handleRestart(p.slug)}
                          disabled={actionLoading}
                          className="px-3 py-1.5 bg-surface hover:bg-gold/10 text-gold-light text-xs font-semibold rounded-lg"
                        >
                          Restart
                        </button>
                        <button
                          onClick={() => handleStop(p.slug)}
                          disabled={actionLoading}
                          className="px-3 py-1.5 bg-surface hover:bg-rose-950/60 text-rose-300 text-xs font-semibold rounded-lg"
                        >
                          Stop
                        </button>
                      </>
                    ) : (
                      <button
                        onClick={() => handleLaunch(p.slug)}
                        disabled={actionLoading}
                        className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-lg shadow-xs"
                      >
                        Run App
                      </button>
                    )}

                    <a
                      href={getZipDownloadUrl(p.slug)}
                      download
                      className="px-3 py-1.5 bg-surface hover:bg-edge text-fg text-xs font-semibold rounded-lg"
                    >
                      ZIP
                    </a>

                    <button
                      onClick={() => onInspectProject(p.slug)}
                      className="px-3 py-1.5 bg-gold hover:bg-gold-light text-midnight text-xs font-semibold rounded-lg shadow-xs"
                    >
                      View Code
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* ------------------------------------------------------------------- */}
      {/* Logs Modal */}
      {/* ------------------------------------------------------------------- */}
      {activeLogModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-card rounded-xl shadow-xl max-w-3xl w-full flex flex-col max-h-[85vh] border border-edge">
            {/* Modal Header */}
            <div className="p-4 border-b border-edge flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-fg">
                  Logs: <span className="text-gold">{activeLogModal.slug}</span>
                </h3>
                <p className="text-xs text-muted">Sanitized process & build output logs</p>
              </div>
              <button
                onClick={() => setActiveLogModal(null)}
                className="text-muted hover:text-fg text-lg font-bold p-1"
              >
                ✕
              </button>
            </div>

            {/* Tab selection */}
            <div className="flex border-b border-edge bg-surface px-4 pt-2 gap-2 text-xs">
              {['backend', 'frontend', 'deps', 'validation', 'runtime'].map((tab) => (
                <button
                  key={tab}
                  onClick={() => switchLogTab(tab)}
                  className={`px-3 py-1.5 font-semibold capitalize border-b-2 ${
                    activeLogModal.type === tab
                      ? 'border-gold text-gold bg-card rounded-t'
                      : 'border-transparent text-muted hover:text-fg'
                  }`}
                >
                  {tab === 'deps' ? 'Dependencies' : tab}
                </button>
              ))}
            </div>

            {/* Log Content */}
            <div className="p-4 flex-1 overflow-auto bg-slate-950 rounded-b-xl">
              {activeLogModal.loading ? (
                <div className="text-muted text-xs font-mono p-4">Loading log data...</div>
              ) : (
                <pre className="text-xs font-mono text-emerald-400 whitespace-pre-wrap break-words leading-relaxed">
                  {activeLogModal.content}
                </pre>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ------------------------------------------------------------------- */}
      {/* Error Details & Auto-Fix Modal */}
      {/* ------------------------------------------------------------------- */}
      {activeFixModal && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-xs flex items-center justify-center p-4 z-50">
          <div className="bg-card rounded-xl shadow-xl max-w-4xl w-full flex flex-col max-h-[90vh] border border-edge">
            {/* Modal Header */}
            <div className="p-4 border-b border-edge flex items-center justify-between">
              <div>
                <h3 className="text-base font-bold text-fg">
                  Autonomous Error Management & Auto-Fix: <span className="text-gold">{activeFixModal.slug}</span>
                </h3>
                <p className="text-xs text-muted">
                  Workflow: Detect → Classify → Propose → Backup → Apply → Revalidate → Human Approval
                </p>
              </div>
              <button
                onClick={() => setActiveFixModal(null)}
                className="text-muted hover:text-fg text-lg font-bold p-1"
              >
                ✕
              </button>
            </div>

            {/* Workflow steps visualizer */}
            <div className="bg-surface p-3 border-b border-edge flex items-center justify-between text-[11px] overflow-x-auto gap-2">
              <span className="font-semibold text-gold-light">1. Detected</span>
              <span className="text-muted">→</span>
              <span className="font-semibold text-gold-light">2. Classified</span>
              <span className="text-muted">→</span>
              <span className="font-semibold text-blue-400">3. Proposal Generated</span>
              <span className="text-muted">→</span>
              <span className="font-semibold text-amber-400">4. Safety Backup</span>
              <span className="text-muted">→</span>
              <span className="font-semibold text-emerald-400">5. Applied & Revalidated</span>
            </div>

            {/* Modal Body */}
            <div className="p-5 flex-1 overflow-auto flex flex-col gap-5">
              {/* Actions row */}
              <div className="flex items-center justify-between bg-gold/10 p-3 rounded-lg border border-edge">
                <div>
                  <h4 className="text-xs font-bold text-fg">Autonomous Repair Engine</h4>
                  <p className="text-[11px] text-muted">
                    Runs deterministic repairs (pip/npm install) and generates Ollama AI patches for approval.
                  </p>
                </div>
                <button
                  onClick={() => handleRunAutoFix(activeFixModal.slug)}
                  disabled={activeFixModal.loading}
                  className="px-4 py-2 bg-gold hover:bg-gold-light text-midnight text-xs font-semibold rounded-lg shadow-xs flex items-center gap-1.5"
                >
                  {activeFixModal.loading ? 'Processing...' : 'Run Auto-Fix Pipeline'}
                </button>
              </div>

              {/* Pending Proposals (Human Approval Needed) */}
              {activeFixModal.proposals.length > 0 && (
                <div className="flex flex-col gap-3">
                  <h4 className="text-xs font-bold text-amber-300 uppercase tracking-wider flex items-center gap-1.5">
                    <span>⚠️ Pending AI Patches Awaiting Your Approval ({activeFixModal.proposals.length})</span>
                  </h4>
                  {activeFixModal.proposals.map((patch) => (
                    <div
                      key={patch.patch_id}
                      className="bg-amber-950/35 border border-amber-800/50 rounded-lg p-4 flex flex-col gap-2"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-fg font-mono">
                          Target: {patch.file_to_modify}
                        </span>
                        <span className="text-[10px] bg-amber-900/40 text-amber-300 border border-amber-800/50 px-2 py-0.5 rounded font-bold">
                          Approval Required
                        </span>
                      </div>
                      <p className="text-xs text-fg">{patch.explanation}</p>
                      <p className="text-[11px] text-muted">
                        <span className="font-semibold">Reason:</span> {patch.reason} |{' '}
                        <span className="font-semibold">Impact:</span> {patch.potential_impact}
                      </p>

                      {/* Proposed Changes Code Preview */}
                      <pre className="bg-slate-900 text-emerald-400 p-3 rounded text-[11px] font-mono max-h-40 overflow-auto">
                        {patch.proposed_changes}
                      </pre>

                      <div className="flex justify-end gap-2 mt-2">
                        <button
                          onClick={() => handleRejectPatch(patch.patch_id)}
                          className="px-3 py-1.5 bg-surface hover:bg-edge text-fg text-xs font-semibold rounded"
                        >
                          Reject Patch
                        </button>
                        <button
                          onClick={() => handleApplyPatch(activeFixModal.slug, patch)}
                          className="px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded shadow-xs"
                        >
                          Approve & Apply Patch
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Detected Errors List */}
              <div className="flex flex-col gap-2">
                <h4 className="text-xs font-bold text-fg uppercase tracking-wider">
                  Detected Issues ({activeFixModal.errors.length})
                </h4>
                {activeFixModal.errors.length === 0 ? (
                  <div className="p-4 bg-emerald-950/40 text-emerald-300 rounded-lg text-xs border border-emerald-800/60">
                    ✓ Clean project: No static, dependency, or syntax errors detected.
                  </div>
                ) : (
                  <div className="flex flex-col gap-2">
                    {activeFixModal.errors.map((err, idx) => (
                      <div
                        key={err.error_id || idx}
                        className="p-3 bg-card border border-edge rounded-lg text-xs flex flex-col gap-1"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-bold text-rose-400 uppercase tracking-wide text-[10px]">
                            [{err.category}] {err.severity}
                          </span>
                          <span className="text-[11px] font-mono text-muted">
                            {err.file_path ? `${err.file_path}${err.line_number ? `:${err.line_number}` : ''}` : 'General'}
                          </span>
                        </div>
                        <p className="text-fg font-medium">{err.message}</p>
                        {err.suggested_solution && (
                          <p className="text-[11px] text-gold-light">
                            <span className="font-semibold">Suggestion:</span> {err.suggested_solution}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Repair History */}
              {activeFixModal.history.length > 0 && (
                <div className="flex flex-col gap-2 mt-2 pt-4 border-t border-edge">
                  <h4 className="text-xs font-bold text-fg uppercase tracking-wider">
                    Recent Repair History ({activeFixModal.history.length})
                  </h4>
                  <div className="flex flex-col gap-1.5 text-xs">
                    {activeFixModal.history.slice(-5).map((rep, idx) => (
                      <div
                        key={idx}
                        className="p-2.5 bg-surface border border-edge rounded text-[11px] flex items-center justify-between"
                      >
                        <div>
                          <span className="font-semibold text-fg">
                            Attempt #{rep.attempt_number} [{rep.strategy}]
                          </span>{' '}
                          - {rep.result === 'success' ? '✓ Successful' : 'Remaining issues'}
                          {rep.backup_path && (
                            <span className="text-muted block text-[10px]">
                              Backup: {rep.backup_path}
                            </span>
                          )}
                        </div>
                        <span className="text-muted text-[10px]">{rep.applied_at?.slice(0, 19)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
