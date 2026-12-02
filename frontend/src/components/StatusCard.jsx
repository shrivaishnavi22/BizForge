/**
 * StatusCard — displays a connection status panel for one service.
 */
import { StatusBadge } from './StatusBadge';

export function StatusCard({ title, status, message, detail, children }) {
  return (
    <div className="bg-card border border-edge rounded-lg p-5 flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <span className="text-sm font-semibold text-fg">{title}</span>
        <StatusBadge status={status} />
      </div>

      {message && (
        <p className="text-xs text-muted leading-relaxed">{message}</p>
      )}

      {detail && (
        <code className="text-xs bg-surface border border-edge rounded px-2 py-1 text-muted font-mono break-all">
          {detail}
        </code>
      )}

      {children}
    </div>
  );
}

