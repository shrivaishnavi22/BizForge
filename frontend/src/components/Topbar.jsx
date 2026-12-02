/**
 * Topbar – top navigation bar.
 * Phase 9: Shows current user avatar + name on right; logout button added.
 */
import { useAuth } from '../context/AuthContext';

export function Topbar({ title, onRefresh, refreshing, onMenuClick, backendStatus, ollamaStatus, onNavigate }) {
  const { user, logout } = useAuth();
  const backendOnline = backendStatus && !backendStatus.loading && backendStatus.online;
  const ollamaOnline  = ollamaStatus  && !ollamaStatus.loading  && ollamaStatus.reachable;

  return (
    <header className="h-14 border-b border-edge bg-card flex items-center justify-between px-4 md:px-6 shrink-0 gap-4">
      <div className="flex items-center gap-3 min-w-0">
        {/* Mobile menu button */}
        <button
          type="button"
          onClick={onMenuClick}
          className="lg:hidden p-1.5 rounded-md text-muted hover:text-fg hover:bg-surface transition-colors"
          aria-label="Open menu"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 6h16M4 12h16M4 18h16" />
          </svg>
        </button>

        <h1 className="text-sm font-semibold text-fg truncate">{title}</h1>
      </div>

      <div className="flex items-center gap-2.5 shrink-0">
        {/* Live status pills */}
        <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-surface border border-edge text-xs">
          <span className={`w-1.5 h-1.5 rounded-full ${backendOnline ? 'bg-emerald-500' : 'bg-red-500'}`} />
          <span className="text-muted font-medium">FastAPI :{8000}</span>
        </div>

        <div className="hidden md:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-surface border border-edge text-xs">
          <span className={`w-1.5 h-1.5 rounded-full ${ollamaOnline ? 'bg-emerald-500' : 'bg-red-500'}`} />
          <span className="text-muted font-medium">
            Ollama {ollamaOnline ? 'Online' : 'Offline'}
          </span>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={refreshing}
          className="flex items-center gap-1.5 text-xs text-muted hover:text-fg border border-edge hover:border-gold/30 rounded-lg px-3 py-1.5 transition-colors disabled:opacity-40 disabled:cursor-not-allowed bg-card shadow-2xs"
          title="Refresh all status checks"
        >
          <svg
            className={`w-3 h-3 ${refreshing ? 'animate-spin' : ''}`}
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={2}
          >
            <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          <span className="hidden sm:inline font-medium">Refresh</span>
        </button>

        {/* User avatar / profile shortcut */}
        {user && (
          <button
            type="button"
            onClick={() => onNavigate && onNavigate('profile')}
            title={`${user.full_name || user.email} · Click for profile`}
            className="flex items-center gap-2 px-2 py-1 rounded-lg hover:bg-surface transition-colors"
          >
            <div className="w-7 h-7 rounded-full bg-gold flex items-center justify-center flex-shrink-0">
              <span className="text-midnight text-[11px] font-bold uppercase">
                {(user.full_name || user.email || 'U')[0]}
              </span>
            </div>
            <span className="hidden md:block text-xs font-medium text-fg max-w-[120px] truncate">
              {user.full_name || user.email}
            </span>
          </button>
        )}
      </div>
    </header>
  );
}
