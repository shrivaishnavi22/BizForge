/**
 * DashboardPage — professional overview dashboard.
 * Shows real data: project counts, Ollama status, recent projects, quick actions.
 * No fake statistics — all data sourced from real API calls.
 */
import { useState, useEffect } from 'react';
import { StatusCard } from '../components/StatusCard';
import { fetchProjects, fetchProjectStats, fetchDatabaseHealth, fetchGeneratedProjects } from '../services/api';

function QuickActionCard({ icon, title, description, actionLabel, onClick, primary }) {
  return (
    <div className="bg-card border border-edge rounded-xl p-5 flex flex-col gap-3 hover:border-gold/30 hover:shadow-sm transition-all">
      <div className={`w-9 h-9 rounded-lg flex items-center justify-center ${primary ? 'bg-gold' : 'bg-surface'}`}>
        <span className={primary ? 'text-midnight' : 'text-muted'}>{icon}</span>
      </div>
      <div>
        <p className="text-sm font-semibold text-fg">{title}</p>
        <p className="text-xs text-muted mt-0.5 leading-relaxed">{description}</p>
      </div>
      <button
        type="button"
        onClick={onClick}
        className={`mt-auto self-start px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
          primary
            ? 'bg-gold hover:bg-gold-light text-midnight'
            : 'border border-edge hover:border-gold/30 hover:bg-surface text-fg'
        }`}
      >
        {actionLabel}
      </button>
    </div>
  );
}

function StatItem({ label, value, sub }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-2xl font-bold text-fg tabular-nums">{value}</span>
      <span className="text-xs font-medium text-fg">{label}</span>
      {sub && <span className="text-xs text-muted">{sub}</span>}
    </div>
  );
}

export function DashboardPage({ backendStatus, ollamaStatus, modelsStatus, onNavigate, onOpenProject }) {
  const [recentProjects, setRecentProjects] = useState([]);
  const [stats, setStats] = useState(null);
  const [dbHealth, setDbHealth] = useState(null);
  const [runningAppsCount, setRunningAppsCount] = useState(0);
  const [loadingProjects, setLoadingProjects] = useState(false);

  useEffect(() => {
    async function loadRecent() {
      setLoadingProjects(true);
      const [statsRes, projectsRes, dbRes, genRes] = await Promise.all([
        fetchProjectStats(),
        fetchProjects(),
        fetchDatabaseHealth(),
        fetchGeneratedProjects(),
      ]);
      setLoadingProjects(false);
      if (statsRes.data?.data) {
        setStats(statsRes.data.data);
      }
      if (projectsRes.data?.data) {
        setRecentProjects(projectsRes.data.data.slice(0, 3));
      }
      if (dbRes.data?.data) {
        setDbHealth(dbRes.data.data);
      }
      if (genRes.data?.data) {
        const running = genRes.data.data.filter((p) => p.is_running).length;
        setRunningAppsCount(running);
      }
    }
    loadRecent();
  }, []);

  function getBackendStatusKey() {
    if (backendStatus.loading) return 'loading';
    return backendStatus.online ? 'online' : 'offline';
  }

  function getOllamaStatusKey() {
    if (ollamaStatus.loading) return 'loading';
    return ollamaStatus.reachable ? 'online' : 'offline';
  }

  function getDbStatusKey() {
    if (!dbHealth) return 'loading';
    return (dbHealth.connected ?? dbHealth.healthy) ? 'online' : 'warning';
  }

  const totalProjects = stats?.total ?? null;
  const approvedCount = stats?.approved_count ?? 0;

  return (
    <div className="flex flex-col gap-8">

      {/* Welcome + CTA */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-fg">Welcome to BizForge AI</h2>
          <p className="text-sm text-muted mt-1">
            Your local-first AI software factory. No cloud APIs — everything runs on your machine.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('forge')}
          className="px-4 py-2.5 rounded-lg bg-gold hover:bg-gold-light text-midnight text-sm font-semibold flex items-center gap-2 shadow-sm transition-colors self-start sm:self-auto"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
          </svg>
          Create New Software
        </button>
      </div>

      {/* Stats Row */}
      <div className="bg-card border border-edge rounded-xl p-5 shadow-sm">
        <div className="grid grid-cols-2 md:grid-cols-5 gap-6 divide-x divide-edge">
          <StatItem
            label="Total Projects"
            value={totalProjects === null ? '—' : totalProjects}
            sub={approvedCount > 0 ? `${approvedCount} approved` : 'Saved plans'}
          />
          <div className="pl-6">
            <StatItem
              label="Running Apps"
              value={runningAppsCount}
              sub={runningAppsCount === 1 ? '1 active process' : `${runningAppsCount} active processes`}
            />
          </div>
          <div className="pl-6">
            <StatItem
              label="Ollama Status"
              value={ollamaStatus.loading ? '…' : ollamaStatus.reachable ? 'Online' : 'Offline'}
              sub={ollamaStatus.url || 'localhost:11434'}
            />
          </div>
          <div className="pl-6">
            <StatItem
              label="AI Models"
              value={modelsStatus.loading ? '…' : modelsStatus.count ?? 0}
              sub="Locally installed"
            />
          </div>
          <div className="pl-6">
            <StatItem
              label="Backend"
              value={backendStatus.loading ? '…' : backendStatus.online ? 'Online' : 'Offline'}
              sub="FastAPI service"
            />
          </div>
        </div>
      </div>

      {/* AI System Status */}
      <section>
        <h3 className="text-xs font-semibold text-muted uppercase tracking-wider mb-3">
          System Status
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <StatusCard
            title="FastAPI Backend"
            status={getBackendStatusKey()}
            message={
              backendStatus.loading
                ? 'Connecting to backend...'
                : backendStatus.error || backendStatus.message
            }
            detail="http://localhost:8000/api/health"
          />
          <StatusCard
            title={`Database Persistence (${dbHealth?.active_backend === 'mongodb' ? 'MongoDB' : 'JSON Storage'})`}
            status={getDbStatusKey()}
            message={
              !dbHealth
                ? 'Connecting to storage engine...'
                : (dbHealth.connected ?? dbHealth.healthy)
                ? `Active engine: ${(dbHealth.active_backend || dbHealth.adapter || 'json').toUpperCase()} (operational)`
                : `Engine issue: ${dbHealth.error || 'Fallback mode active'}`
            }
            detail={dbHealth?.mongodb_available ? 'mongodb://localhost:27017' : 'backend/data/ (JSON)'}
          />
          <StatusCard
            title="Local AI (Ollama)"
            status={getOllamaStatusKey()}
            message={
              ollamaStatus.loading
                ? 'Checking Ollama...'
                : ollamaStatus.error || ollamaStatus.message
            }
            detail={ollamaStatus.url || 'http://localhost:11434'}
          >
            {!ollamaStatus.loading && ollamaStatus.reachable && modelsStatus.models?.length > 0 && (
              <div className="mt-1 flex flex-wrap gap-1.5">
                {modelsStatus.models.slice(0, 2).map((m) => (
                  <span
                    key={m.name}
                    className="text-[11px] px-2 py-0.5 rounded bg-surface border border-edge text-muted font-mono"
                  >
                    {m.name}
                  </span>
                ))}
                {modelsStatus.models.length > 2 && (
                  <span className="text-[11px] text-muted py-0.5">
                    +{modelsStatus.models.length - 2} more
                  </span>
                )}
              </div>
            )}
            {!ollamaStatus.loading && !ollamaStatus.reachable && (
              <div className="mt-2 p-2.5 bg-surface border border-edge rounded-lg">
                <p className="text-xs text-muted font-mono">ollama pull qwen2.5-coder:1.5b</p>
              </div>
            )}
          </StatusCard>
        </div>
      </section>

      {/* Quick Actions */}
      <section>
        <h3 className="text-xs font-semibold text-muted uppercase tracking-wider mb-3">
          Quick Actions
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <QuickActionCard
            primary
            icon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
              </svg>
            }
            title="Start New Project"
            description="Describe your business software in plain English and let the AI plan it."
            actionLabel="Open App Forge →"
            onClick={() => onNavigate('forge')}
          />
          <QuickActionCard
            icon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            }
            title="Project Plans"
            description="Browse, filter, and resume all saved software requirement analyses."
            actionLabel="View Plans →"
            onClick={() => onNavigate('projects')}
          />
          <QuickActionCard
            icon={
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
              </svg>
            }
            title="Generated Apps"
            description="View, inspect, and launch your AI-generated full-stack applications."
            actionLabel="Browse Apps →"
            onClick={() => onNavigate('generated')}
          />
        </div>
      </section>

      {/* Recent Projects */}
      <section>
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-xs font-semibold text-muted uppercase tracking-wider">
            Recent Project Plans
          </h3>
          {!loadingProjects && totalProjects > 0 && (
            <button
              type="button"
              onClick={() => onNavigate('projects')}
              className="text-xs text-gold hover:text-gold-light font-medium transition-colors"
            >
              View all ({totalProjects}) →
            </button>
          )}
        </div>

        {loadingProjects && (
          <div className="border border-edge rounded-xl p-8 text-center bg-card">
            <div className="w-5 h-5 border-2 border-gold border-t-transparent rounded-full animate-spin mx-auto mb-2" />
            <p className="text-xs text-muted">Loading recent plans...</p>
          </div>
        )}

        {!loadingProjects && recentProjects.length === 0 && (
          <div className="border border-edge rounded-xl p-10 bg-card text-center">
            <div className="w-10 h-10 rounded-full bg-surface flex items-center justify-center mx-auto mb-3">
              <svg className="w-5 h-5 text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <p className="text-sm font-semibold text-fg">No software plans yet</p>
            <p className="text-xs text-muted mt-1 max-w-xs mx-auto">
              Start by describing your business software idea in the App Forge.
            </p>
            <button
              type="button"
              onClick={() => onNavigate('forge')}
              className="mt-4 px-4 py-2 rounded-lg bg-gold text-midnight text-xs font-semibold hover:bg-gold-light transition-colors"
            >
              Describe Your Software
            </button>
          </div>
        )}

        {!loadingProjects && recentProjects.length > 0 && (
          <div className="flex flex-col gap-2">
            {recentProjects.map((p) => (
              <div
                key={p.id}
                className="p-4 bg-card border border-edge rounded-xl flex items-center justify-between gap-4 hover:border-gold/30 transition-colors shadow-sm"
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span
                      className={`text-[10px] px-2 py-0.5 rounded-full font-semibold uppercase tracking-wider border ${
                        p.approval_status === 'approved'
                          ? 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60'
                          : p.approval_status === 'planned'
                          ? 'bg-gold/10 text-gold-light border-edge'
                          : 'bg-amber-900/40 text-amber-300 border-amber-800/50'
                      }`}
                    >
                      {p.approval_status}
                    </span>
                    <span className="text-sm font-semibold text-fg truncate">{p.project_name}</span>
                    <span className="text-xs text-muted hidden sm:inline">· {p.category}</span>
                  </div>
                  <p className="text-xs text-muted mt-1 line-clamp-1">
                    {p.analysis?.project_info?.description || p.original_description}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => onOpenProject(p.id)}
                  className="px-3 py-1.5 rounded-lg border border-edge hover:border-gold/30 hover:bg-surface text-xs font-semibold text-fg shrink-0 transition-colors"
                >
                  Open Plan
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
