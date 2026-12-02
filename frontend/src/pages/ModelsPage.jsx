/**
 * ModelsPage — full Ollama model management page.
 * Shows live connection status, installed models with size, refresh and
 * install guide if no models are found.
 */
import { useState, useEffect } from 'react';
import { StatusBadge } from '../components/StatusBadge';
import { fetchAiStatus, fetchAiModels, selectActiveModel } from '../services/api';

function formatSize(mb) {
  if (!mb && mb !== 0) return '—';
  if (mb >= 1024) return `${(mb / 1024).toFixed(1)} GB`;
  return `${mb} MB`;
}

function ModelRow({ model, isFirst, isActive, onSelect, selecting }) {
  return (
    <div className={`flex items-center justify-between gap-4 px-4 py-3.5 ${!isFirst ? 'border-t border-edge' : ''}`}>
      <div className="flex items-center gap-3 min-w-0">
        <div className="w-8 h-8 rounded-lg bg-surface border border-edge flex items-center justify-center shrink-0">
          <svg className="w-4 h-4 text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
          </svg>
        </div>
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <p className="text-sm font-semibold text-fg truncate">{model.name}</p>
            {isActive && (
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-950/40 text-emerald-300 border border-emerald-800/60">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
                ACTIVE
              </span>
            )}
          </div>
          {model.digest && (
            <p className="text-xs text-muted font-mono truncate">{model.digest}</p>
          )}
        </div>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        {model.modified_at && (
          <span className="text-xs text-muted hidden sm:inline">
            {new Date(model.modified_at).toLocaleDateString()}
          </span>
        )}
        <span className="text-xs font-semibold text-fg bg-surface border border-edge px-2.5 py-1 rounded-lg">
          {formatSize(model.size_mb)}
        </span>
        {isActive ? (
          <span className="text-xs font-medium text-emerald-400 px-2 py-1 flex items-center gap-1">
            ✓ In Use
          </span>
        ) : (
          <button
            type="button"
            onClick={() => onSelect(model.name)}
            disabled={selecting}
            className="px-2.5 py-1 rounded-lg border border-edge hover:border-gold hover:text-gold hover:bg-gold/10 text-xs font-medium text-muted transition-colors disabled:opacity-50"
          >
            {selecting ? 'Setting…' : 'Set Active'}
          </button>
        )}
      </div>
    </div>
  );
}

export function ModelsPage({ ollamaStatus, modelsStatus, onRefresh }) {
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [activeModel, setActiveModel] = useState(null);
  const [selectingModel, setSelectingModel] = useState(null);

  useEffect(() => {
    let isMounted = true;
    async function checkActive() {
      const res = await fetchAiStatus();
      if (res.data?.data?.active_model && isMounted) {
        setActiveModel(res.data.data.active_model);
      }
    }
    checkActive();
    return () => {
      isMounted = false;
    };
  }, [modelsStatus]);

  async function handleSelectModel(modelName) {
    setSelectingModel(modelName);
    const res = await selectActiveModel(modelName);
    setSelectingModel(null);
    if (res.data?.data?.active_model) {
      setActiveModel(res.data.data.active_model);
      onRefresh?.();
    }
  }

  async function handleTestConnection() {
    setTesting(true);
    setTestResult(null);
    const [statusRes, modelsRes] = await Promise.all([
      fetchAiStatus(),
      fetchAiModels(),
    ]);
    setTesting(false);

    if (statusRes.error) {
      setTestResult({ ok: false, message: statusRes.error });
    } else {
      const d = statusRes.data?.data || {};
      setTestResult({
        ok: d.reachable ?? false,
        message: d.reachable
          ? `Connected · ${modelsRes.data?.data?.count ?? 0} model(s) installed`
          : d.message || 'Ollama is not reachable',
      });
    }
  }

  const ollamaOk = !ollamaStatus.loading && ollamaStatus.reachable;
  const noModels =
    !modelsStatus.loading &&
    modelsStatus.available &&
    modelsStatus.models.length === 0;
  const hasModels =
    !modelsStatus.loading &&
    modelsStatus.available &&
    modelsStatus.models.length > 0;

  return (
    <div className="max-w-3xl mx-auto flex flex-col gap-6">

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-fg">AI Models</h2>
          <p className="text-sm text-muted mt-1">
            Locally installed Ollama models available on this machine.
          </p>
        </div>

        <button
          type="button"
          onClick={onRefresh}
          className="px-3.5 py-2 rounded-lg border border-edge hover:border-gold/30 hover:bg-surface text-xs font-semibold text-fg self-start sm:self-auto flex items-center gap-2 transition-colors"
        >
          <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
          </svg>
          Refresh
        </button>
      </div>

      {/* Ollama Connection Card */}
      <div className="bg-card border border-edge rounded-xl p-5 shadow-sm">
        <div className="flex items-start justify-between gap-4 flex-wrap">
          <div>
            <p className="text-sm font-semibold text-fg">Ollama Service</p>
            <p className="text-xs text-muted mt-0.5 font-mono">
              {ollamaStatus.url || 'http://localhost:11434'}
            </p>
            {!ollamaStatus.loading && ollamaStatus.message && (
              <p className="text-xs text-muted mt-1">{ollamaStatus.message}</p>
            )}
          </div>

          <div className="flex items-center gap-3">
            <StatusBadge
              status={ollamaStatus.loading ? 'loading' : ollamaStatus.reachable ? 'online' : 'offline'}
            />
            <button
              type="button"
              onClick={handleTestConnection}
              disabled={testing}
              className="px-3 py-1.5 rounded-lg border border-edge hover:border-gold/30 hover:bg-surface text-xs font-semibold text-fg transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {testing ? 'Testing…' : 'Test Connection'}
            </button>
          </div>
        </div>

        {testResult && (
          <div
            className={`mt-4 p-3 rounded-lg border text-xs font-medium ${
              testResult.ok
                ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-300'
                : 'bg-red-950/40 border-red-800/60 text-red-300'
            }`}
          >
            {testResult.ok ? '✓ ' : '✗ '}{testResult.message}
          </div>
        )}
      </div>

      {/* Loading */}
      {modelsStatus.loading && (
        <div className="bg-card border border-edge rounded-xl p-10 text-center shadow-sm">
          <div className="w-5 h-5 border-2 border-gold border-t-transparent rounded-full animate-spin mx-auto mb-2" />
          <p className="text-xs text-muted">Querying Ollama for installed models...</p>
        </div>
      )}

      {/* Ollama not reachable */}
      {!modelsStatus.loading && !modelsStatus.available && (
        <div className="bg-card border border-edge rounded-xl p-6 shadow-sm">
          <div className="flex items-start gap-3 mb-4">
            <div className="w-8 h-8 rounded-lg bg-red-950/40 border border-red-800/60 flex items-center justify-center shrink-0 mt-0.5">
              <svg className="w-4 h-4 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
            </div>
            <div>
              <p className="text-sm font-semibold text-fg">Cannot reach Ollama</p>
              <p className="text-xs text-muted mt-0.5">
                {modelsStatus.error || modelsStatus.message || 'Make sure Ollama is installed and running.'}
              </p>
            </div>
          </div>

          <div className="p-4 bg-surface border border-edge rounded-lg font-mono text-xs space-y-1.5">
            <p className="text-muted text-[11px] uppercase tracking-wide font-sans font-semibold mb-2">
              Recommended models for 8 GB RAM
            </p>
            <p className="text-gold-light">
              ollama pull qwen2.5-coder:1.5b
              <span className="text-muted ml-2 font-sans">— ~1 GB · fast coding model</span>
            </p>
            <p className="text-gold-light">
              ollama pull phi3.5:mini
              <span className="text-muted ml-2 font-sans">— ~2.2 GB · general purpose</span>
            </p>
            <p className="text-gold-light">
              ollama pull deepseek-coder:1.3b
              <span className="text-muted ml-2 font-sans">— ~0.7 GB · smallest coding model</span>
            </p>
          </div>
        </div>
      )}

      {/* No models installed */}
      {noModels && (
        <div className="bg-card border border-edge rounded-xl p-6 shadow-sm">
          <div className="flex items-start gap-3 mb-4">
            <div className="w-8 h-8 rounded-lg bg-amber-950/35 border border-amber-800/50 flex items-center justify-center shrink-0 mt-0.5">
              <svg className="w-4 h-4 text-amber-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <div>
              <p className="text-sm font-semibold text-fg">No models installed</p>
              <p className="text-xs text-muted mt-0.5">
                Ollama is running but no models are available. Pull at least one to start generating.
              </p>
            </div>
          </div>

          <div className="p-4 bg-surface border border-edge rounded-lg font-mono text-xs space-y-1.5">
            <p className="text-muted text-[11px] uppercase tracking-wide font-sans font-semibold mb-2">
              How to install a model
            </p>
            <p className="text-gold-light">ollama pull qwen2.5-coder:1.5b</p>
            <p className="text-gold-light">ollama pull deepseek-coder:1.3b</p>
          </div>
        </div>
      )}

      {/* Models list */}
      {hasModels && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-muted uppercase tracking-wider">
              Installed Models
            </h3>
            <span className="text-xs text-muted">{modelsStatus.count} model{modelsStatus.count !== 1 ? 's' : ''}</span>
          </div>

          <div className="bg-card border border-edge rounded-xl shadow-sm overflow-hidden">
            {modelsStatus.models.map((model, i) => (
              <ModelRow
                key={model.name}
                model={model}
                isFirst={i === 0}
                isActive={activeModel === model.name}
                onSelect={handleSelectModel}
                selecting={selectingModel === model.name}
              />
            ))}
          </div>
        </div>
      )}

      {/* Install guide (always shown at bottom when Ollama is online) */}
      {ollamaOk && (
        <div className="bg-surface border border-edge rounded-xl p-5">
          <h4 className="text-xs font-semibold text-fg mb-3">How to install additional models</h4>
          <div className="font-mono text-xs space-y-1.5">
            <p className="text-muted text-[11px] uppercase tracking-wide font-sans font-semibold mb-1.5">
              Run in your terminal
            </p>
            <p className="text-gold-light">
              ollama pull qwen2.5-coder:7b
              <span className="text-muted ml-2 font-sans">— best for code generation</span>
            </p>
            <p className="text-gold-light">
              ollama pull llama3.2:3b
              <span className="text-muted ml-2 font-sans">— fast general purpose</span>
            </p>
            <p className="text-gold-light">
              ollama pull codellama:7b
              <span className="text-muted ml-2 font-sans">— Meta's coding model</span>
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
