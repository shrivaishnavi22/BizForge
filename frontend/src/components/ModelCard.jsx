/**
 * ModelCard — displays metadata for one locally available Ollama model.
 */
function formatMB(mb) {
  if (mb >= 1024) return `${(mb / 1024).toFixed(1)} GB`;
  return `${mb} MB`;
}

export function ModelCard({ model }) {
  return (
    <div className="border border-edge rounded-lg px-4 py-3 flex items-center justify-between gap-4 bg-surface hover:bg-card transition-colors">
      <div className="flex flex-col gap-0.5 min-w-0">
        <span className="text-sm font-medium text-fg truncate">{model.name}</span>
        {model.digest && (
          <span className="text-xs text-muted font-mono">{model.digest}</span>
        )}
      </div>
      <div className="flex flex-col items-end gap-0.5 shrink-0">
        <span className="text-xs font-medium text-muted">{formatMB(model.size_mb)}</span>
        {model.modified_at && (
          <span className="text-xs text-muted">
            {new Date(model.modified_at).toLocaleDateString()}
          </span>
        )}
      </div>
    </div>
  );
}

