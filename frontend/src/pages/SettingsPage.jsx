/**
 * SettingsPage — Configuration for local Ollama AI, generation preferences,
 * workspace paths, and platform defaults.
 */
import { useState, useEffect } from 'react';
import { fetchAiStatus, fetchAiModels } from '../services/api';

export function SettingsPage({ ollamaStatus, modelsStatus, onRefresh }) {
  const [ollamaUrl, setOllamaUrl] = useState(
    localStorage.getItem('bizforge_ollama_url') || 'http://localhost:11434'
  );
  const [defaultModel, setDefaultModel] = useState(
    localStorage.getItem('bizforge_default_model') || 'qwen2.5-coder:1.5b'
  );
  const [workspacePath, setWorkspacePath] = useState(
    localStorage.getItem('bizforge_workspace_path') || 'generated_projects/'
  );
  const [autoOpenApp, setAutoOpenApp] = useState(
    localStorage.getItem('bizforge_auto_open') === 'true'
  );
  const [verboseLogs, setVerboseLogs] = useState(
    localStorage.getItem('bizforge_verbose_logs') !== 'false'
  );

  const [availableModels, setAvailableModels] = useState([]);
  const [testingConnection, setTestingConnection] = useState(false);
  const [testResult, setTestResult] = useState(null);
  const [saveSuccess, setSaveSuccess] = useState(false);
  const [validationError, setValidationError] = useState(null);

  useEffect(() => {
    async function load() {
      const res = await fetchAiModels();
      if (res.data?.data?.models) {
        setAvailableModels(res.data.data.models);
      }
    }
    load();
  }, []);

  async function handleTestConnection() {
    setTestingConnection(true);
    setTestResult(null);
    const res = await fetchAiStatus();
    setTestingConnection(false);
    if (res.data?.data?.reachable) {
      setTestResult({
        success: true,
        message: `Successfully connected to Ollama at ${ollamaUrl}.`,
      });
    } else {
      setTestResult({
        success: false,
        message:
          res.data?.data?.message ||
          `Cannot reach Ollama at ${ollamaUrl}. Ensure Ollama is running.`,
      });
    }
  }

  function handleSave(e) {
    e.preventDefault();
    setValidationError(null);
    setSaveSuccess(false);

    // Validate URL format
    if (!ollamaUrl.startsWith('http://') && !ollamaUrl.startsWith('https://')) {
      setValidationError('Ollama Base URL must start with http:// or https://');
      return;
    }

    if (!defaultModel.trim()) {
      setValidationError('Default AI model name cannot be empty.');
      return;
    }

    // Save preferences to localStorage
    localStorage.setItem('bizforge_ollama_url', ollamaUrl.trim());
    localStorage.setItem('bizforge_default_model', defaultModel.trim());
    localStorage.setItem('bizforge_workspace_path', workspacePath.trim());
    localStorage.setItem('bizforge_auto_open', String(autoOpenApp));
    localStorage.setItem('bizforge_verbose_logs', String(verboseLogs));

    setSaveSuccess(true);
    if (onRefresh) onRefresh();
    setTimeout(() => setSaveSuccess(false), 3500);
  }

  function handleResetDefaults() {
    setOllamaUrl('http://localhost:11434');
    setDefaultModel('qwen2.5-coder:1.5b');
    setWorkspacePath('generated_projects/');
    setAutoOpenApp(false);
    setVerboseLogs(true);
    setValidationError(null);
  }

  return (
    <div className="max-w-4xl mx-auto flex flex-col gap-6 pb-16">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-edge pb-5">
        <div>
          <h1 className="text-xl font-bold text-fg">Settings & Preferences</h1>
          <p className="text-xs text-muted mt-0.5">
            Configure local AI connection, generation defaults, and workspace directory.
          </p>
        </div>
        <button
          type="button"
          onClick={handleResetDefaults}
          className="text-xs text-muted hover:text-fg font-medium px-3 py-1.5 border border-edge rounded-lg hover:bg-surface transition-colors self-start sm:self-auto"
        >
          Reset to Defaults
        </button>
      </div>

      {/* Success Notification */}
      {saveSuccess && (
        <div className="p-3.5 bg-emerald-950/40 border border-emerald-800/60 text-emerald-300 text-xs rounded-xl flex items-center gap-2">
          <span className="w-5 h-5 rounded-full bg-emerald-600 text-white flex items-center justify-center text-[10px] font-bold">
            ✓
          </span>
          <span className="font-medium">Settings saved successfully!</span>
        </div>
      )}

      {/* Error Notification */}
      {validationError && (
        <div className="p-3.5 bg-rose-950/40 border border-rose-800/60 text-rose-300 text-xs rounded-xl flex items-center gap-2">
          <span className="w-5 h-5 rounded-full bg-rose-600 text-white flex items-center justify-center text-[10px] font-bold">
            !
          </span>
          <span className="font-medium">{validationError}</span>
        </div>
      )}

      <form onSubmit={handleSave} className="flex flex-col gap-6">
        {/* Section 1: Ollama Service Configuration */}
        <section className="bg-card border border-edge rounded-xl p-6 shadow-xs space-y-4">
          <div className="flex items-center justify-between border-b border-edge pb-3">
            <div>
              <h2 className="text-sm font-bold text-fg">Local AI Engine (Ollama)</h2>
              <p className="text-xs text-muted mt-0.5">
                Communication settings for your local LLM runtime. Zero cloud APIs or keys needed.
              </p>
            </div>
            <span
              className={`text-[10px] px-2.5 py-1 rounded-full font-bold uppercase tracking-wider ${
                ollamaStatus?.reachable
                  ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-800/60'
                  : 'bg-rose-950/40 text-rose-300 border border-rose-800/60'
              }`}
            >
              {ollamaStatus?.reachable ? 'Connected' : 'Offline'}
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-fg mb-1.5">
                Ollama Base URL <span className="text-rose-500">*</span>
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={ollamaUrl}
                  onChange={(e) => setOllamaUrl(e.target.value)}
                  className="flex-1 px-3 py-2 border rounded-lg border-edge bg-surface text-fg text-xs font-mono focus:outline-none focus:ring-2 focus:ring-gold"
                  placeholder="http://localhost:11434"
                  required
                />
                <button
                  type="button"
                  onClick={handleTestConnection}
                  disabled={testingConnection}
                  className="px-3 py-2 bg-surface hover:bg-edge text-fg rounded-lg text-xs font-semibold shrink-0 transition-colors"
                >
                  {testingConnection ? 'Testing...' : 'Test'}
                </button>
              </div>
              <p className="text-[11px] text-muted mt-1">Default local port is 11434.</p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-fg mb-1.5">
                Default AI Model <span className="text-rose-500">*</span>
              </label>
              {availableModels.length > 0 ? (
                <select
                  value={defaultModel}
                  onChange={(e) => setDefaultModel(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg border-edge text-xs bg-surface text-fg focus:outline-none focus:ring-2 focus:ring-gold"
                >
                  {availableModels.map((m) => (
                    <option key={m.name} value={m.name}>
                      {m.name} ({m.size_mb} MB)
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  value={defaultModel}
                  onChange={(e) => setDefaultModel(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg border-edge bg-surface text-fg text-xs font-mono focus:outline-none focus:ring-2 focus:ring-gold"
                  placeholder="qwen2.5-coder:1.5b"
                  required
                />
              )}
              <p className="text-[11px] text-muted mt-1">
                Lightweight model recommended for 8 GB RAM laptops.
              </p>
            </div>
          </div>

          {/* Test Result Message */}
          {testResult && (
            <div
              className={`p-3 rounded-lg text-xs font-medium border ${
                testResult.success
                  ? 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60'
                  : 'bg-rose-950/40 text-rose-300 border-rose-800/60'
              }`}
            >
              {testResult.message}
            </div>
          )}
        </section>

        {/* Section 2: Generation Workspace Settings */}
        <section className="bg-card border border-edge rounded-xl p-6 shadow-xs space-y-4">
          <div className="border-b border-edge pb-3">
            <h2 className="text-sm font-bold text-fg">Workspace & Code Generation</h2>
            <p className="text-xs text-muted mt-0.5">
              Control where generated applications are stored and how they are handled.
            </p>
          </div>

          <div>
            <label className="block text-xs font-semibold text-fg mb-1.5">
              Generated Projects Workspace Directory
            </label>
            <input
              type="text"
              value={workspacePath}
              onChange={(e) => setWorkspacePath(e.target.value)}
              className="w-full px-3 py-2 border rounded-lg border-edge text-xs font-mono bg-surface text-fg"
              readOnly
            />
            <p className="text-[11px] text-muted mt-1">
              Projects are created as isolated folders inside your BizForge AI directory.
            </p>
          </div>

          <div className="space-y-3 pt-2">
            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={verboseLogs}
                onChange={(e) => setVerboseLogs(e.target.checked)}
                className="w-4 h-4 rounded text-gold border-edge focus:ring-gold"
              />
              <div>
                <p className="text-xs font-semibold text-fg">Verbose Generation Logs</p>
                <p className="text-[11px] text-muted">
                  Stream step-by-step file generation and test logs in real-time.
                </p>
              </div>
            </label>

            <label className="flex items-center gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={autoOpenApp}
                onChange={(e) => setAutoOpenApp(e.target.checked)}
                className="w-4 h-4 rounded text-gold border-edge focus:ring-gold"
              />
              <div>
                <p className="text-xs font-semibold text-fg">Auto-navigate to Generated App</p>
                <p className="text-[11px] text-muted">
                  Automatically open the application dashboard when code generation finishes.
                </p>
              </div>
            </label>
          </div>
        </section>

        {/* Section 3: Hardware & Environment Profile */}
        <section className="bg-card border border-edge rounded-xl p-6 shadow-xs space-y-3">
          <div className="border-b border-edge pb-3">
            <h2 className="text-sm font-bold text-fg">Hardware Profile & Constraints</h2>
            <p className="text-xs text-muted mt-0.5">
              Optimized for Windows 11 on Intel Core 3 100U with 8 GB RAM.
            </p>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 bg-surface rounded-lg border border-edge">
              <span className="text-muted block text-[10px] uppercase font-semibold">Context Window</span>
              <span className="font-bold text-fg mt-0.5 block">4,096 tokens</span>
            </div>
            <div className="p-3 bg-surface rounded-lg border border-edge">
              <span className="text-muted block text-[10px] uppercase font-semibold">Max Model Size</span>
              <span className="font-bold text-fg mt-0.5 block">&lt; 3.0 GB</span>
            </div>
            <div className="p-3 bg-surface rounded-lg border border-edge">
              <span className="text-muted block text-[10px] uppercase font-semibold">Cloud LLMs</span>
              <span className="font-bold text-emerald-400 mt-0.5 block">Disabled (100% Local)</span>
            </div>
            <div className="p-3 bg-surface rounded-lg border border-edge">
              <span className="text-muted block text-[10px] uppercase font-semibold">Inference Timeout</span>
              <span className="font-bold text-fg mt-0.5 block">120 seconds</span>
            </div>
          </div>
        </section>

        {/* Submit Button */}
        <div className="flex justify-end gap-3 pt-2">
          <button
            type="submit"
            className="px-5 py-2.5 bg-gold hover:bg-gold-light text-midnight rounded-xl text-xs font-semibold shadow-xs transition-colors cursor-pointer"
          >
            Save Preferences
          </button>
        </div>
      </form>
    </div>
  );
}

