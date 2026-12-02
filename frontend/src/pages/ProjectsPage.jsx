/**
 * ProjectsPage — view, search, filter, and manage saved software project plans.
 * Supports search by name, status filter dropdown, card list with status badges,
 * and delete with confirm dialog. Proper empty state shown when no projects.
 */
import { useState, useEffect } from 'react';
import { fetchProjects, deleteProject } from '../services/api';

const STATUS_FILTERS = [
  { value: 'all', label: 'All Statuses' },
  { value: 'draft', label: 'Draft' },
  { value: 'analyzed', label: 'Analyzed' },
  { value: 'planned', label: 'Planned' },
  { value: 'approved', label: 'Approved' },
];

const CATEGORY_FILTERS = [
  { value: 'all', label: 'All Categories' },
  { value: 'Portfolio', label: 'Portfolio' },
  { value: 'CRM', label: 'CRM' },
  { value: 'Inventory', label: 'Inventory' },
  { value: 'Task Management', label: 'Task Management' },
  { value: 'E-Commerce', label: 'E-Commerce' },
  { value: 'Landing Page', label: 'Landing Page' },
];

function statusBadgeClasses(status) {
  switch (status) {
    case 'approved':
      return 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60';
    case 'planned':
      return 'bg-gold/10 text-gold-light border-edge';
    case 'analyzed':
      return 'bg-violet-950/40 text-violet-300 border-violet-800/50';
    case 'draft':
    default:
      return 'bg-amber-900/40 text-amber-300 border-amber-800/50';
  }
}

function ConfirmDialog({ projectName, onConfirm, onCancel, deleting }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-black/40" onClick={onCancel} />
      <div className="relative bg-card border border-edge rounded-xl shadow-lg p-6 max-w-sm w-full">
        <div className="w-10 h-10 rounded-full bg-red-950/40 border border-red-800/60 flex items-center justify-center mx-auto mb-4">
          <svg className="w-5 h-5 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </div>
        <h3 className="text-sm font-bold text-fg text-center">Delete Project Plan</h3>
        <p className="text-xs text-muted text-center mt-2 leading-relaxed">
          Are you sure you want to permanently delete <span className="font-semibold text-fg">"{projectName}"</span>?
          This action cannot be undone.
        </p>
        <div className="flex gap-3 mt-5">
          <button
            type="button"
            onClick={onCancel}
            disabled={deleting}
            className="flex-1 px-4 py-2 rounded-lg border border-edge text-sm font-semibold text-fg hover:bg-surface transition-colors disabled:opacity-50"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={deleting}
            className="flex-1 px-4 py-2 rounded-lg bg-red-600 hover:bg-red-700 text-white text-sm font-semibold transition-colors disabled:opacity-50"
          >
            {deleting ? 'Deleting…' : 'Delete'}
          </button>
        </div>
      </div>
    </div>
  );
}

export function ProjectsPage({ onOpenProject, onNewProject }) {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [confirmDelete, setConfirmDelete] = useState(null); // { id, name }
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    loadProjects();
  }, []);

  async function loadProjects() {
    setLoading(true);
    setError(null);
    const res = await fetchProjects();
    setLoading(false);
    if (res.error) {
      setError(res.error);
      return;
    }
    setProjects(res.data?.data || []);
  }

  async function handleConfirmDelete() {
    if (!confirmDelete) return;
    setDeleting(true);
    const res = await deleteProject(confirmDelete.id);
    setDeleting(false);
    if (res.error) {
      setError(`Failed to delete: ${res.error}`);
      setConfirmDelete(null);
      return;
    }
    setProjects((prev) => prev.filter((p) => p.id !== confirmDelete.id));
    setConfirmDelete(null);
  }

  const filteredProjects = projects.filter((p) => {
    const matchesSearch =
      !search || p.project_name?.toLowerCase().includes(search.toLowerCase());
    const matchesStatus =
      statusFilter === 'all' || p.approval_status === statusFilter;
    const matchesCategory =
      categoryFilter === 'all' || (p.category || '').toLowerCase().includes(categoryFilter.toLowerCase());
    return matchesSearch && matchesStatus && matchesCategory;
  });

  return (
    <>
      {confirmDelete && (
        <ConfirmDialog
          projectName={confirmDelete.name}
          onConfirm={handleConfirmDelete}
          onCancel={() => setConfirmDelete(null)}
          deleting={deleting}
        />
      )}

      <div className="max-w-5xl mx-auto flex flex-col gap-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-bold text-fg">Project Plans</h2>
            <p className="text-sm text-muted mt-1">
              All saved software requirement analyses and architecture proposals.
            </p>
          </div>

          <button
            type="button"
            onClick={onNewProject}
            className="px-4 py-2.5 rounded-lg bg-gold hover:bg-gold-light text-midnight text-sm font-semibold flex items-center gap-2 shadow-sm transition-colors shrink-0 self-start sm:self-auto"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
            </svg>
            Create New Software
          </button>
        </div>

        {/* Search + Filters */}
        <div className="flex flex-col sm:flex-row gap-3">
          {/* Search */}
          <div className="relative flex-1">
            <svg
              className="absolute left-3 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-muted pointer-events-none"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input
              type="text"
              placeholder="Search by project name…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full pl-9 pr-4 py-2 text-sm border border-edge rounded-lg bg-surface text-fg placeholder-muted focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent transition-shadow"
            />
          </div>

          {/* Category filter */}
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="px-3 py-2 text-sm border border-edge rounded-lg bg-surface text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent cursor-pointer"
          >
            {CATEGORY_FILTERS.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>

          {/* Status filter */}
          <div className="flex items-center gap-2">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="px-3 py-2 text-sm border border-edge rounded-lg bg-surface text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent cursor-pointer"
            >
              {STATUS_FILTERS.map((f) => (
                <option key={f.value} value={f.value}>{f.label}</option>
              ))}
            </select>

            <button
              type="button"
              onClick={loadProjects}
              disabled={loading}
              className="p-2 rounded-lg border border-edge hover:border-gold/30 hover:bg-surface text-muted hover:text-fg transition-colors disabled:opacity-50"
              title="Refresh projects"
            >
              <svg className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              </svg>
            </button>
          </div>
        </div>

        {/* Result count */}
        {!loading && !error && (
          <p className="text-xs text-muted -mt-3">
            {filteredProjects.length} of {projects.length} plan{projects.length !== 1 ? 's' : ''}
            {categoryFilter !== 'all' ? ` · category "${categoryFilter}"` : ''}
            {statusFilter !== 'all' ? ` · status "${statusFilter}"` : ''}
            {search ? ` · matching "${search}"` : ''}
          </p>
        )}

        {/* Loading */}
        {loading && (
          <div className="p-12 text-center bg-card rounded-xl border border-edge shadow-sm">
            <div className="w-6 h-6 border-2 border-gold border-t-transparent rounded-full animate-spin mx-auto mb-2" />
            <p className="text-xs text-muted">Loading saved plans...</p>
          </div>
        )}

        {/* Error */}
        {error && !loading && (
          <div className="p-4 rounded-xl bg-red-950/40 border border-red-800/60 text-red-300 text-sm flex items-center gap-2">
            <svg className="w-4 h-4 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
            {error}
          </div>
        )}

        {/* Empty state */}
        {!loading && !error && filteredProjects.length === 0 && (
          <div className="p-12 text-center bg-card rounded-xl border border-edge shadow-sm">
            <div className="w-12 h-12 rounded-full bg-surface flex items-center justify-center mx-auto mb-3">
              <svg className="w-6 h-6 text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
            </div>
            <h3 className="text-base font-semibold text-fg">No project plans found</h3>
            <p className="text-xs text-muted mt-1 max-w-sm mx-auto">
              {projects.length === 0
                ? 'You have not analyzed any business software requirements yet. Start with our 4-step AI planner.'
                : `No plans match your current filters. Try clearing the search or changing the status filter.`}
            </p>
            {projects.length === 0 ? (
              <button
                type="button"
                onClick={onNewProject}
                className="mt-4 px-4 py-2 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold inline-flex items-center gap-1.5 transition-colors"
              >
                Create First Software Plan
              </button>
            ) : (
              <button
                type="button"
                onClick={() => { setSearch(''); setStatusFilter('all'); setCategoryFilter('all'); }}
                className="mt-4 px-4 py-2 rounded-lg border border-edge hover:bg-surface text-fg text-xs font-semibold transition-colors"
              >
                Clear Filters
              </button>
            )}
          </div>
        )}

        {/* Projects grid */}
        {!loading && !error && filteredProjects.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {filteredProjects.map((p) => {
              const isApproved = p.approval_status === 'approved';
              return (
                <div
                  key={p.id}
                  className="bg-card p-5 rounded-xl border border-edge hover:border-gold/30 transition-all flex flex-col justify-between shadow-sm"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2 mb-2.5">
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded-full font-semibold uppercase tracking-wider border ${statusBadgeClasses(p.approval_status)}`}
                      >
                        {p.approval_status}
                      </span>
                      <span className="text-xs text-muted font-mono shrink-0">#{p.id}</span>
                    </div>

                    <h3 className="text-sm font-bold text-fg leading-snug">{p.project_name}</h3>
                    <p className="text-xs font-medium text-gold mt-0.5">{p.category}</p>

                    <p className="text-xs text-muted mt-2 line-clamp-3 leading-relaxed">
                      {p.analysis?.project_info?.description || p.original_description}
                    </p>

                    {/* Module tags */}
                    {p.analysis?.functional?.modules?.length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1">
                        {p.analysis.functional.modules.slice(0, 3).map((m, i) => (
                          <span
                            key={i}
                            className="text-[10px] px-2 py-0.5 bg-surface text-fg rounded border border-edge font-medium"
                          >
                            {m.name}
                          </span>
                        ))}
                        {p.analysis.functional.modules.length > 3 && (
                          <span className="text-[10px] px-1.5 py-0.5 text-muted">
                            +{p.analysis.functional.modules.length - 3} more
                          </span>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 pt-3 border-t border-edge flex items-center justify-between text-xs">
                    <span className="text-muted">
                      {new Date(p.updated_at).toLocaleDateString()}
                    </span>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setConfirmDelete({ id: p.id, name: p.project_name })}
                        className="px-2.5 py-1 text-muted hover:text-red-400 font-medium transition-colors rounded"
                        title="Delete project"
                      >
                        Delete
                      </button>
                      <button
                        type="button"
                        onClick={() => onOpenProject(p.id)}
                        className="px-3 py-1.5 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold transition-colors flex items-center gap-1"
                      >
                        <span>{isApproved ? 'View Plan' : 'Resume Plan'}</span>
                        <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                        </svg>
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </>
  );
}
