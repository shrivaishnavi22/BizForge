/**
 * StatusBadge — a simple coloured pill that shows online/offline/loading state.
 */
export function StatusBadge({ status }) {
  const variants = {
    online:   'bg-emerald-950/40 text-emerald-300 border border-emerald-800/60',
    offline:  'bg-red-950/40 text-red-300 border border-red-800/60',
    loading:  'bg-surface text-muted border border-edge',
    warning:  'bg-amber-900/40 text-amber-300 border border-amber-800/50',
  };

  const labels = {
    online:  'Online',
    offline: 'Offline',
    loading: 'Checking...',
    warning: 'Warning',
  };

  const dots = {
    online:  'bg-emerald-500',
    offline: 'bg-red-500',
    loading: 'bg-muted animate-pulse',
    warning: 'bg-amber-500',
  };

  const key = status || 'loading';

  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded text-xs font-medium ${variants[key]}`}>
      <span className={`w-1.5 h-1.5 rounded-full ${dots[key]}`} />
      {labels[key]}
    </span>
  );
}

