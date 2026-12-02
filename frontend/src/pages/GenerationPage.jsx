/**
 * GenerationPage — Real-time progress, live logs, file viewer,
 * application launcher, and ZIP download for Phase 3 Code Generation.
 */
import { useState, useEffect, useRef, useCallback } from 'react';
import {
  getGenerationStatus,
  getGenerationLogs,
  getGenerationFiles,
  launchGeneratedApp,
  stopGeneratedApp,
  getGeneratedAppStatus,
  fetchGeneratedFileContent,
  getZipDownloadUrl,
  retryGeneration,
} from '../services/api';

const STAGES = [
  { id: 'preparing_project', name: 'Preparing project', step: 1 },
  { id: 'generating_backend', name: 'Generating backend', step: 2 },
  { id: 'generating_frontend', name: 'Generating frontend', step: 3 },
  { id: 'creating_database', name: 'Creating database integration', step: 4 },
  { id: 'implementing_business_logic', name: 'Implementing business logic', step: 5 },
  { id: 'running_validation', name: 'Running validation', step: 6 },
  { id: 'preparing_application', name: 'Preparing application', step: 7 },
];

export function GenerationPage({ generationId, projectSlug, onBackToProjects }) {
  const [job, setJob] = useState(null);
  const [logs, setLogs] = useState([]);
  const [fileList, setFileList] = useState([]);
  const [selectedFilePath, setSelectedFilePath] = useState(null);
  const [selectedFileContent, setSelectedFileContent] = useState('');
  const [loadingFile, setLoadingFile] = useState(false);
  const [appRunning, setAppRunning] = useState(false);
  const [appStatusInfo, setAppStatusInfo] = useState(null);
  const [launching, setLaunching] = useState(false);
  const [stopping, setStopping] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  const logEndRef = useRef(null);
  const autoLaunchedRef = useRef(false);

  const viewFile = useCallback(async (slug, path) => {
    setSelectedFilePath(path);
    setLoadingFile(true);
    const res = await fetchGeneratedFileContent(slug, path);
    setLoadingFile(false);
    if (res.data?.data?.content !== undefined) {
      setSelectedFileContent(res.data.data.content);
    }
  }, []);

  const loadFiles = useCallback(async (genId, slug) => {
    const res = await getGenerationFiles(genId);
    if (res.data?.data?.files) {
      const files = res.data.data.files;
      setFileList(files);
      if (files.length > 0) {
        viewFile(slug, files[0].path);
      }
    }
  }, [viewFile]);

  const checkAppStatus = useCallback(async (genId) => {
    const res = await getGeneratedAppStatus(genId);
    if (res.data?.data) {
      const info = res.data.data;
      setAppRunning(info.running && info.healthy);
      setAppStatusInfo(info);
    }
  }, []);

  // Poll status & logs while running, or load project if inspecting slug
  useEffect(() => {
    let isMounted = true;
    let timer = null;

    async function initInspection() {
      const filesRes = await getGenerationFiles(projectSlug);
      if (!isMounted) return;
      setJob({
        job_id: projectSlug,
        slug: projectSlug,
        project_name: projectSlug.replace(/-/g, ' '),
        status: 'completed',
        progress: 100,
        current_stage: 'preparing_application',
        stage_message: 'Project generated and inspected from disk.',
      });
      if (filesRes.data?.data?.files) {
        const files = filesRes.data.data.files;
        setFileList(files);
        if (files.length > 0) {
          const contentRes = await fetchGeneratedFileContent(projectSlug, files[0].path);
          if (contentRes.data?.data?.content !== undefined && isMounted) {
            setSelectedFilePath(files[0].path);
            setSelectedFileContent(contentRes.data.data.content);
          }
        }
      }
      const statusRes = await getGeneratedAppStatus(projectSlug);
      if (statusRes.data?.data && isMounted) {
        setAppRunning(statusRes.data.data.running && statusRes.data.data.healthy);
        setAppStatusInfo(statusRes.data.data);
      }
    }

    if (!generationId && projectSlug) {
      initInspection();
      return () => {
        isMounted = false;
      };
    }

    if (!generationId) return;

    async function poll() {
      const [statusRes, logsRes] = await Promise.all([
        getGenerationStatus(generationId),
        getGenerationLogs(generationId),
      ]);

      if (!isMounted) return;

      if (statusRes.data?.data) {
        const j = statusRes.data.data;
        setJob(j);

        if (j.status === 'completed') {
          // Load files list
          loadFiles(generationId, j.slug);
          checkAppStatus(generationId);

          // Auto-launch the generated application if not already started
          if (!autoLaunchedRef.current) {
            autoLaunchedRef.current = true;
            setTimeout(() => {
              handleLaunch();
            }, 500);
          }
        } else if (j.status === 'failed') {
          setErrorMsg(j.error || 'Generation failed.');
        } else {
          // Continue polling
          timer = setTimeout(poll, 1000);
        }
      }

      if (logsRes.data?.data) {
        setLogs(logsRes.data.data);
      }
    }

    poll();

    return () => {
      isMounted = false;
      if (timer) clearTimeout(timer);
    };
  }, [generationId, projectSlug, loadFiles, checkAppStatus]);

  // Auto-scroll logs
  useEffect(() => {
    if (logEndRef.current) {
      logEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [logs]);

  async function handleLaunch() {
    const targetId = generationId || job?.slug;
    if (!targetId) return;
    setLaunching(true);
    setErrorMsg(null);
    const res = await launchGeneratedApp(targetId, 8010);
    setLaunching(false);
    if (res.error) {
      setErrorMsg(`Failed to launch application: ${res.error}`);
      return;
    }
    if (res.data?.data) {
      setAppRunning(res.data.data.healthy || false);
      setAppStatusInfo(res.data.data);
    }
    // Poll status after 1 sec
    setTimeout(() => checkAppStatus(targetId), 1000);
  }

  async function handleStop() {
    const targetId = generationId || job?.slug;
    if (!targetId) return;
    setStopping(true);
    const res = await stopGeneratedApp(targetId);
    setStopping(false);
    if (res.error) {
      setErrorMsg(`Failed to stop application: ${res.error}`);
      return;
    }
    setAppRunning(false);
    setAppStatusInfo(null);
  }

  async function handleRetry() {
    const targetId = generationId;
    if (!targetId) return;
    setErrorMsg(null);
    const res = await retryGeneration(targetId);
    if (res.error) {
      setErrorMsg(res.error);
      return;
    }
    window.location.reload();
  }

  const isCompleted = job?.status === 'completed';
  const isFailed = job?.status === 'failed';
  const currentStageIndex = STAGES.findIndex((s) => s.id === job?.current_stage);

  return (
    <div className="max-w-6xl mx-auto flex flex-col gap-6 pb-16">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-edge pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider bg-purple-950/40 text-purple-300 border border-purple-800/50">
              Phase 3 · Software Factory
            </span>
            <span className="text-xs text-muted font-mono">Job: {generationId}</span>
          </div>
          <h1 className="text-2xl font-bold text-fg mt-1">
            {job?.project_name || 'Generating Software Project'}
          </h1>
          <p className="text-xs text-muted mt-0.5">
            Generating full-stack code, database models, business logic, and automated tests.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {isCompleted && job?.slug && (
            <a
              href={getZipDownloadUrl(job.slug)}
              download
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 shadow-xs transition-colors"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
              </svg>
              <span>Download ZIP</span>
            </a>
          )}

          <button
            onClick={onBackToProjects}
            className="px-3.5 py-2 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface"
          >
            ← Projects List
          </button>
        </div>
      </div>

      {/* Error alert */}
      {errorMsg && (
        <div className="p-4 bg-rose-950/40 border border-rose-800/60 text-rose-300 text-xs rounded-xl flex items-start justify-between gap-3">
          <div>
            <p className="font-bold">Generation Notice</p>
            <p className="mt-0.5">{errorMsg}</p>
          </div>
          {isFailed && (
            <button
              onClick={handleRetry}
              className="px-3 py-1 bg-rose-600 text-white font-semibold rounded text-xs hover:bg-rose-700"
            >
              Retry Generation
            </button>
          )}
        </div>
      )}

      {/* Progress & 7-Stage Tracker */}
      <div className="bg-card p-5 rounded-xl border border-edge shadow-xs space-y-4">
        <div className="flex items-center justify-between text-xs">
          <span className="font-bold uppercase tracking-wider text-fg">
            {job?.stage_message || 'Initializing generation...'}
          </span>
          <span className="font-bold text-gold font-mono text-sm">{job?.progress || 0}%</span>
        </div>

        {/* Progress Bar */}
        <div className="w-full h-2.5 bg-surface rounded-full overflow-hidden">
          <div
            className={`h-full transition-all duration-500 ${
              isCompleted ? 'bg-emerald-600' : isFailed ? 'bg-rose-600' : 'bg-gold'
            }`}
            style={{ width: `${job?.progress || 5}%` }}
          />
        </div>

        {/* 7 Stages Steps */}
        <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-7 gap-2 pt-2">
          {STAGES.map((s, idx) => {
            const isStageDone = isCompleted || (currentStageIndex > idx);
            const isStageCurrent = job?.current_stage === s.id && !isCompleted && !isFailed;

            return (
              <div
                key={s.id}
                className={`p-2.5 rounded-lg border text-left transition-all ${
                  isStageCurrent
                    ? 'border-gold bg-gold/10 shadow-xs'
                    : isStageDone
                    ? 'border-edge bg-card'
                    : 'border-edge bg-surface opacity-60'
                }`}
              >
                <div className="flex items-center gap-1.5 mb-1">
                  <span
                    className={`w-4 h-4 rounded-full flex items-center justify-center text-[10px] font-bold ${
                      isStageDone
                        ? 'bg-emerald-600 text-white'
                        : isStageCurrent
                        ? 'bg-gold text-midnight animate-pulse'
                        : 'bg-edge text-muted'
                    }`}
                  >
                    {isStageDone ? '✓' : s.step}
                  </span>
                  <span className="text-[10px] font-bold text-muted uppercase">Stage {s.step}</span>
                </div>
                <p className="text-[11px] font-semibold text-fg leading-tight">{s.name}</p>
              </div>
            );
          })}
        </div>
      </div>

      {/* Completion Banner & Run App Controls */}
      {isCompleted && (
        <div className="bg-emerald-950/40 border border-emerald-800/60 rounded-xl p-5 shadow-xs flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="w-6 h-6 rounded-full bg-emerald-600 text-white flex items-center justify-center text-xs font-bold">
                ✓
              </span>
              <h3 className="text-base font-bold text-emerald-200">
                Software Generation Complete & Ready to Run!
              </h3>
            </div>
            <p className="text-xs text-emerald-300 mt-1">
              Project created at: <code className="bg-emerald-900/40 px-1.5 py-0.5 rounded font-mono font-semibold text-emerald-200">BizForge-AI/generated_projects/{job?.slug}/</code>
            </p>
            {appStatusInfo?.frontend_url && (
              <div className="mt-2.5 inline-flex items-center gap-2 px-3 py-1.5 bg-emerald-900/40 border border-emerald-800/60 rounded-lg text-xs font-bold text-emerald-200">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                <span>Working Website URL:</span>
                <a
                  href={appStatusInfo.frontend_url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline font-mono text-emerald-300 hover:text-emerald-100 font-extrabold"
                >
                  {appStatusInfo.frontend_url}
                </a>
              </div>
            )}
            <div className="mt-2 flex flex-wrap gap-2 text-xs text-muted">
              <span className="px-2 py-0.5 bg-card border border-emerald-800/60 rounded text-emerald-300 font-medium">
                {fileList.length} Files Generated
              </span>
              <span className="px-2 py-0.5 bg-card border border-emerald-800/60 rounded text-emerald-300 font-medium">
                FastAPI + React 19 + Tailwind
              </span>
              <span className="px-2 py-0.5 bg-card border border-emerald-800/60 rounded text-emerald-300 font-medium">
                MongoDB Document Store Integrated
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2.5 shrink-0">
            {appRunning ? (
              <div className="flex items-center gap-2 flex-wrap">
                <span className="flex items-center gap-1.5 text-xs text-emerald-300 font-bold bg-card px-3 py-1.5 rounded-lg border border-emerald-800/60">
                  <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                  Running (Backend :{appStatusInfo?.port || 8010})
                </span>
                {appStatusInfo?.frontend_url && (
                  <a
                    href={appStatusInfo.frontend_url}
                    target="_blank"
                    rel="noreferrer"
                    className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold shadow-xs"
                  >
                    Open Application ↗
                  </a>
                )}
                <a
                  href={appStatusInfo?.docs_url || 'http://localhost:8010/docs'}
                  target="_blank"
                  rel="noreferrer"
                  className="px-3.5 py-2 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold shadow-xs"
                >
                  API Docs ↗
                </a>
                <button
                  onClick={handleStop}
                  disabled={stopping}
                  className="px-3 py-2 rounded-lg bg-edge hover:bg-rose-950/60 text-rose-300 text-xs font-semibold"
                >
                  {stopping ? 'Stopping...' : 'Stop'}
                </button>
              </div>
            ) : (
              <button
                onClick={handleLaunch}
                disabled={launching}
                className="px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-bold flex items-center gap-2 shadow-xs transition-colors"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <span>{launching ? 'Launching Local App...' : 'Run Application'}</span>
              </button>
            )}
          </div>
        </div>
      )}

      {/* Main split: File Explorer (if completed) or Live Terminal */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Terminal Logs Window */}
        <div className="bg-slate-900 rounded-xl border border-edge p-4 flex flex-col h-96 shadow-md">
          <div className="flex items-center justify-between pb-3 border-b border-edge text-xs">
            <div className="flex items-center gap-2">
              <span className="w-2.5 h-2.5 rounded-full bg-rose-500 inline-block" />
              <span className="w-2.5 h-2.5 rounded-full bg-amber-500 inline-block" />
              <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 inline-block" />
              <span className="text-muted font-mono ml-2">generation_engine.log</span>
            </div>
            <span className="text-[11px] text-muted font-mono">{logs.length} entries</span>
          </div>

          <div className="flex-1 overflow-auto mt-3 font-mono text-xs text-muted space-y-1 pr-2">
            {logs.map((l, i) => (
              <div key={i} className="flex items-start gap-2">
                <span className="text-muted select-none">[{l.timestamp}]</span>
                <span className={l.message.includes('ERROR') ? 'text-rose-400 font-bold' : l.message.includes('SUCCESS') ? 'text-emerald-400 font-bold' : ''}>
                  {l.message}
                </span>
              </div>
            ))}
            <div ref={logEndRef} />
          </div>
        </div>

        {/* Source File Explorer & Viewer */}
        <div className="bg-card rounded-xl border border-edge overflow-hidden flex flex-col h-96 shadow-xs">
          <div className="bg-surface p-3 border-b border-edge flex items-center justify-between text-xs">
            <span className="font-bold text-fg">Generated Project Files</span>
            <span className="text-muted font-mono text-[11px] truncate max-w-xs">{selectedFilePath || ''}</span>
          </div>

          <div className="flex-1 flex overflow-hidden">
            {/* File List */}
            <div className="w-52 border-r border-edge overflow-auto bg-surface p-2 space-y-1 shrink-0 text-xs">
              {fileList.length === 0 ? (
                <p className="text-[11px] text-muted p-2">Generating files...</p>
              ) : (
                fileList.map((f) => {
                  const active = selectedFilePath === f.path;
                  return (
                    <button
                      key={f.path}
                      onClick={() => viewFile(job?.slug, f.path)}
                      className={`w-full text-left px-2 py-1.5 rounded truncate font-mono text-[11px] transition-colors ${
                        active
                          ? 'bg-gold text-midnight font-semibold'
                          : 'text-fg hover:bg-edge'
                      }`}
                      title={f.path}
                    >
                      {f.path.split('/').pop()}
                      <span className="text-[9px] block text-muted truncate">{f.path}</span>
                    </button>
                  );
                })
              )}
            </div>

            {/* File Content Preview */}
            <div className="flex-1 overflow-auto p-4 bg-slate-900 text-fg font-mono text-xs">
              {loadingFile ? (
                <p className="text-muted">Loading file...</p>
              ) : (
                <pre className="whitespace-pre overflow-x-auto leading-relaxed">
                  {selectedFileContent || '// Select a file on the left to inspect generated code'}
                </pre>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
