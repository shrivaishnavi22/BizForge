/**
 * CreateSoftwarePage — 4-Step AI Requirement Analyzer & Architecture Planner.
 *
 * Steps:
 *  1. Describe — Input business requirements, select category and local Ollama model.
 *  2. Analyze  — Review extracted functional, non-functional, and missing/clarification items.
 *  3. Architecture — Review technical architecture, tech stack, API routes, DB entities.
 *  4. Review & Approve — Human approval sign-off, locking plan for Phase 3 code generation.
 */
import { useState, useEffect, useCallback } from 'react';
import {
  analyzeRequirements,
  generateArchitecture,
  fetchProject,
  updateProject,
  approveProject,
  fetchAiModels,
  startGeneration,
} from '../services/api';

const SOFTWARE_CATEGORIES = [
  'Personal Portfolio Websites',
  'Customer Relationship Management (CRM)',
  'Inventory Management Systems',
  'Task Management Applications',
  'Basic E-commerce Websites',
  'Business Websites & Landing Pages',
  'Admin Dashboards & Analytics',
  'Startup Management Tools',
  'Employee Management Systems',
  'Billing and Invoice Management',
  'Appointment and Booking Systems',
  'Custom Business Software',
];

const TEMPLATES = [
  {
    label: 'Developer Portfolio',
    category: 'Personal Portfolio Websites',
    name: 'Personal Portfolio',
    description:
      'Create a personal portfolio website with Home, About, Skills, Projects and Contact pages. Include a responsive design, project cards and a working contact form.',
  },
  {
    label: 'Small Business CRM',
    category: 'Customer Relationship Management (CRM)',
    name: 'Small Business CRM',
    description:
      'Create a small business CRM with customer management, lead tracking, follow-up reminders and an admin dashboard.',
  },
  {
    label: 'Smart Inventory',
    category: 'Inventory Management Systems',
    name: 'Smart Inventory Hub',
    description:
      'Create an inventory management application with products, suppliers, purchases, sales and low-stock alerts.',
  },
  {
    label: 'Task Kanban Board',
    category: 'Task Management Applications',
    name: 'TeamFlow Tasks',
    description:
      'Create a task management application with kanban columns for To Do, In Progress, Review and Done. Include priority tags, assignees, due dates and search filtering.',
  },
  {
    label: 'Store & E-commerce',
    category: 'Basic E-commerce Websites',
    name: 'Nova Market',
    description:
      'Create an e-commerce website with product showcase, category browsing, interactive shopping cart, customer checkout and order tracking.',
  },
  {
    label: 'Business Landing Page',
    category: 'Business Websites & Landing Pages',
    name: 'Apex Solutions',
    description:
      'Create a modern business landing page with hero CTA, feature highlights, services, pricing tiers, customer testimonials and an inquiry contact form.',
  },
];

export function CreateSoftwarePage({
  initialProjectId = null,
  ollamaStatus,
  onNavigate,
  onStartGeneration,
}) {
  // Wizard step: 1 (Describe), 2 (Analyze), 3 (Architecture), 4 (Approve)
  const [currentStep, setCurrentStep] = useState(1);

  // Step 1 Form state
  const [projectName, setProjectName] = useState('');
  const [category, setCategory] = useState('');
  const [description, setDescription] = useState('');
  const [selectedModel, setSelectedModel] = useState('');
  const [availableModels, setAvailableModels] = useState([]);

  // Active project state
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(false);
  const [loadingMessage, setLoadingMessage] = useState('');
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [errorMessage, setErrorMessage] = useState(null);
  const [successToast, setSuccessToast] = useState(null);

  useEffect(() => {
    let interval;
    if (loading) {
      setElapsedSeconds(0);
      interval = setInterval(() => {
        setElapsedSeconds((prev) => prev + 1);
      }, 1000);
    } else {
      setElapsedSeconds(0);
    }
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [loading]);

  // Edit states for step 2 & 3
  const [isEditingRequirements, setIsEditingRequirements] = useState(false);
  const [editedAnalysis, setEditedAnalysis] = useState(null);
  const [isEditingArchitecture, setIsEditingArchitecture] = useState(false);
  const [editedArchitecture, setEditedArchitecture] = useState(null);

  // Step 4 Approval state
  const [approvalNotes, setApprovalNotes] = useState('');
  const [approving, setApproving] = useState(false);
  const [activeTab, setActiveTab] = useState('summary'); // 'summary' | 'requirements' | 'architecture' | 'json'

  const showToast = useCallback((msg) => {
    setSuccessToast(msg);
    setTimeout(() => setSuccessToast(null), 4000);
  }, []);

  // Fetch models on mount
  useEffect(() => {
    async function loadModels() {
      const res = await fetchAiModels();
      if (res.data?.status === 'success' && res.data.data?.models?.length > 0) {
        const models = res.data.data.models;
        setAvailableModels(models);
        setSelectedModel(models[0].name);
      }
    }
    loadModels();
  }, []);

  // Load existing project if initialProjectId provided
  useEffect(() => {
    let ignore = false;
    async function load() {
      if (!initialProjectId) return;
      const res = await fetchProject(initialProjectId);
      if (ignore) return;
      if (res.error) {
        setErrorMessage(`Failed to load project: ${res.error}`);
        return;
      }
      const p = res.data?.data;
      if (p) {
        setProject(p);
        setProjectName(p.project_name || '');
        setCategory(p.category || SOFTWARE_CATEGORIES[0]);
        setDescription(p.original_description || '');
        if (p.analysis) setEditedAnalysis(p.analysis);
        if (p.architecture) setEditedArchitecture(p.architecture);

        if (p.approval_status === 'approved') {
          setCurrentStep(4);
        } else if (p.architecture) {
          setCurrentStep(3);
        } else if (p.analysis) {
          setCurrentStep(2);
        } else {
          setCurrentStep(1);
        }
      }
    }
    load();
    return () => {
      ignore = true;
    };
  }, [initialProjectId]);

  function applyTemplate(t) {
    setProjectName(t.name);
    setCategory(t.category);
    setDescription(t.description);
    setErrorMessage(null);
  }

  // -------------------------------------------------------------------------
  // Handlers
  // -------------------------------------------------------------------------

  async function handleAnalyze() {
    if (!description.trim() || description.trim().length < 10) {
      setErrorMessage('Please provide a detailed requirement description (at least 10 characters).');
      return;
    }
    if (!ollamaStatus.reachable) {
      setErrorMessage(
        'Local AI (Ollama) is currently unreachable. Make sure the Ollama desktop service is running on http://localhost:11434.'
      );
      return;
    }

    setLoading(true);
    setErrorMessage(null);
    setLoadingMessage(`Analyzing business requirements using local model ${selectedModel || 'default'}...`);

    const res = await analyzeRequirements({
      projectName: projectName.trim(),
      category,
      description: description.trim(),
      modelName: selectedModel || undefined,
    });

    setLoading(false);

    if (res.error) {
      setErrorMessage(res.error);
      return;
    }

    const savedProject = res.data?.data;
    setProject(savedProject);
    setEditedAnalysis(savedProject.analysis);
    setCurrentStep(2);
    showToast('Requirements analyzed and categorized successfully!');
  }

  async function handleSaveRequirementEdits() {
    if (!project || !editedAnalysis) return;
    setLoading(true);
    setLoadingMessage('Saving requirement changes...');

    const res = await updateProject(project.id, {
      project_name: editedAnalysis.project_info?.project_name || project.project_name,
      category: editedAnalysis.project_info?.category || project.category,
      analysis: editedAnalysis,
    });

    setLoading(false);
    if (res.error) {
      setErrorMessage(res.error);
      return;
    }

    setProject(res.data?.data);
    setIsEditingRequirements(false);
    showToast('Requirement changes saved successfully.');
  }

  async function handleGenerateArchitecture() {
    if (!project || !project.analysis) return;
    if (!ollamaStatus.reachable) {
      setErrorMessage('Local AI (Ollama) is offline. Architecture generation requires Ollama.');
      return;
    }

    setLoading(true);
    setErrorMessage(null);
    setLoadingMessage(`Designing technical architecture proposal with ${selectedModel || 'local model'}...`);

    const res = await generateArchitecture({
      projectId: project.id,
      projectName: project.project_name,
      category: project.category,
      description: project.original_description,
      analysis: project.analysis,
      modelName: selectedModel || undefined,
    });

    setLoading(false);

    if (res.error) {
      setErrorMessage(res.error);
      return;
    }

    const updated = res.data?.data;
    setProject(updated);
    setEditedArchitecture(updated.architecture);
    setCurrentStep(3);
    showToast('Technical architecture proposal generated!');
  }

  async function handleSaveArchitectureEdits() {
    if (!project || !editedArchitecture) return;
    setLoading(true);
    setLoadingMessage('Saving architecture proposal edits...');

    const res = await updateProject(project.id, {
      architecture: editedArchitecture,
    });

    setLoading(false);
    if (res.error) {
      setErrorMessage(res.error);
      return;
    }

    setProject(res.data?.data);
    setIsEditingArchitecture(false);
    showToast('Architecture proposal updated successfully.');
  }

  async function handleApprove() {
    if (!project) return;
    setApproving(true);
    setErrorMessage(null);

    const res = await approveProject(project.id, approvalNotes);
    setApproving(false);

    if (res.error) {
      setErrorMessage(res.error);
      return;
    }

    const approved = res.data?.data;
    setProject(approved);
    showToast(`Project '${approved.project_name}' approved and locked for Phase 3!`);
  }

  async function handleGenerateSoftware() {
    if (!project) return;
    setLoading(true);
    setLoadingMessage('Initializing software factory generation engine...');

    const res = await startGeneration(project.id);
    setLoading(false);

    if (res.error) {
      setErrorMessage(res.error);
      return;
    }

    const jobData = res.data?.data;
    if (onStartGeneration && jobData?.job_id) {
      onStartGeneration(jobData.job_id, project.id);
    }
  }

  // -------------------------------------------------------------------------
  // Render Helpers
  // -------------------------------------------------------------------------

  const STEPS = [
    { number: 1, title: 'Describe', desc: 'Requirements & Scope' },
    { number: 2, title: 'Analyze', desc: 'AI Decomposition' },
    { number: 3, title: 'Architecture', desc: 'Technical Stack' },
    { number: 4, title: 'Approve', desc: 'Review & Sign-Off' },
  ];

  return (
    <div className="max-w-5xl mx-auto flex flex-col gap-6 pb-12">
      {/* Toast Notification */}
      {successToast && (
        <div className="fixed top-5 right-5 z-50 flex items-center gap-2 bg-emerald-600 text-white px-4 py-3 rounded-lg shadow-lg border border-emerald-500 text-sm animate-fade-in">
          <svg className="w-5 h-5 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
          </svg>
          <span>{successToast}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-edge pb-5">
        <div>
          <h1 className="text-2xl font-bold text-fg">Create New Software</h1>
          <p className="text-sm text-muted mt-1">
            Transform natural language business requirements into an editable, approved technical architecture.
          </p>
        </div>

        {project && (
          <div className="flex items-center gap-3">
            <span className="text-xs text-muted font-mono">ID: {project.id}</span>
            <span
              className={`text-xs px-2.5 py-1 rounded-full font-medium uppercase tracking-wide border ${
                project.approval_status === 'approved'
                  ? 'bg-emerald-950/40 text-emerald-300 border-emerald-800/60'
                  : project.approval_status === 'planned'
                  ? 'bg-gold/10 text-gold-light border-edge'
                  : 'bg-amber-950/40 text-amber-300 border-amber-800/50'
              }`}
            >
              {project.approval_status}
            </span>
          </div>
        )}
      </div>

      {/* Stepper Navigation */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {STEPS.map((s) => {
          const isDone = currentStep > s.number;
          const isCurrent = currentStep === s.number;
          const isAccessible =
            s.number === 1 ||
            (s.number === 2 && project?.analysis) ||
            (s.number === 3 && project?.architecture) ||
            (s.number === 4 && project?.architecture && project?.analysis);

          return (
            <button
              key={s.number}
              type="button"
              disabled={!isAccessible}
              onClick={() => {
                if (isAccessible) setCurrentStep(s.number);
              }}
              className={`p-3 rounded-lg border text-left transition-all ${
                isCurrent
                  ? 'bg-card border-gold shadow-xs ring-1 ring-gold'
                  : isDone
                  ? 'bg-card border-edge hover:border-gold/30'
                  : 'bg-surface border-edge opacity-60 cursor-not-allowed'
              }`}
            >
              <div className="flex items-center gap-2">
                <span
                  className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-semibold ${
                    isCurrent
                      ? 'bg-gold text-midnight'
                      : isDone
                      ? 'bg-emerald-600 text-white'
                      : 'bg-edge text-muted'
                  }`}
                >
                  {isDone ? '✓' : s.number}
                </span>
                <span className="text-sm font-semibold text-fg">{s.title}</span>
              </div>
              <p className="text-xs text-muted mt-1 pl-8 truncate">{s.desc}</p>
            </button>
          );
        })}
      </div>

      {/* Global Error Banner */}
      {errorMessage && (
        <div className="p-4 rounded-lg bg-rose-950/40 border border-rose-800/60 text-rose-300 text-sm flex items-start gap-3">
          <svg className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <div className="flex-1">
            <p className="font-semibold">Operation Notice</p>
            <p className="mt-0.5 whitespace-pre-wrap">{errorMessage}</p>
          </div>
          <button
            onClick={() => setErrorMessage(null)}
            className="text-rose-400 hover:text-rose-200 text-xs font-semibold px-2 py-1"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Global Loading Overlay */}
      {loading && (
        <div className="p-8 rounded-xl bg-card border border-edge shadow-sm text-center flex flex-col items-center justify-center gap-3">
          <div className="w-9 h-9 border-3 border-gold border-t-transparent rounded-full animate-spin" />
          <div className="flex flex-col gap-1 items-center">
            <p className="text-sm font-semibold text-fg">{loadingMessage}</p>
            <div className="inline-flex items-center gap-2 px-2.5 py-0.5 rounded-full bg-gold/10 border border-edge text-xs font-mono font-medium text-gold-light">
              <span className="w-2 h-2 rounded-full bg-gold animate-pulse" />
              Elapsed: {elapsedSeconds}s
            </div>
          </div>
          <p className="text-xs text-muted max-w-lg leading-relaxed">
            {elapsedSeconds > 45
              ? 'Analyzing comprehensive requirements with local Ollama model. Longer prompts (e.g. 5,000+ characters) typically require 1–2 minutes on CPU.'
              : elapsedSeconds > 15
              ? 'Evaluating domain entities, operational workflows, and specifications locally...'
              : 'Processing locally with Ollama. No cloud APIs contacted. Response time depends on prompt complexity and local CPU speed.'}
          </p>
        </div>
      )}

      {/* STEP 1: DESCRIBE */}
      {!loading && currentStep === 1 && (
        <div className="flex flex-col gap-6">
          {/* Ollama Warning if offline */}
          {!ollamaStatus.reachable && (
            <div className="p-4 rounded-lg bg-amber-950/35 border border-amber-800/50 text-amber-200 text-sm flex items-start gap-3">
              <svg className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </svg>
              <div>
                <p className="font-semibold">Local AI Engine (Ollama) is Offline</p>
                <p className="mt-1 text-xs text-amber-300 leading-relaxed">
                  BizForge AI runs 100% locally and does not use paid cloud APIs. To analyze requirements, please launch Ollama:
                </p>
                <div className="mt-2 p-2 bg-amber-900/40 border border-amber-800/50 rounded font-mono text-xs text-amber-200">
                  ollama serve &nbsp;·&nbsp; ollama pull qwen2.5-coder:1.5b
                </div>
              </div>
            </div>
          )}

          {/* Quick Starter Templates */}
          <div className="bg-card p-4 rounded-xl border border-edge">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-semibold text-muted uppercase tracking-wider">
                Quick Starters / Examples
              </span>
              <span className="text-xs text-muted">Click to fill example requirements</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {TEMPLATES.map((t) => (
                <button
                  key={t.label}
                  type="button"
                  onClick={() => applyTemplate(t)}
                  className="px-3 py-1.5 rounded-lg border border-edge bg-surface hover:bg-edge text-xs font-medium text-fg transition-colors"
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>

          {/* Main Input Form */}
          <div className="bg-card p-6 rounded-xl border border-edge flex flex-col gap-5">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              {/* Project Name */}
              <div>
                <label className="block text-xs font-semibold text-fg uppercase tracking-wider mb-1.5">
                  Project Name (Optional)
                </label>
                <input
                  type="text"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="e.g. Retail Inventory Hub"
                  className="w-full px-3.5 py-2.5 rounded-lg border border-edge bg-surface text-sm text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent placeholder:text-muted"
                />
                <p className="text-xs text-muted mt-1">If left blank, the AI will suggest an appropriate name.</p>
              </div>

              {/* Software Category (optional / free-text for any domain) */}
              <div>
                <label className="block text-xs font-semibold text-fg uppercase tracking-wider mb-1.5">
                  Business Domain / Category (Optional)
                </label>
                <input
                  type="text"
                  list="software-category-suggestions"
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  placeholder="Auto-detect from prompt (or enter Restaurant, Hospital, SaaS, Legal...)"
                  className="w-full px-3.5 py-2.5 rounded-lg border border-edge text-sm text-fg bg-surface focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent placeholder:text-muted"
                />
                <datalist id="software-category-suggestions">
                  {SOFTWARE_CATEGORIES.map((cat) => (
                    <option key={cat} value={cat} />
                  ))}
                  <option value="Restaurant & Food Ordering" />
                  <option value="Hospital & Healthcare" />
                  <option value="School & Education" />
                  <option value="Hotel & Hospitality" />
                  <option value="Real Estate" />
                  <option value="SaaS Product" />
                  <option value="Legal Consultancy" />
                </datalist>
                <p className="text-xs text-muted mt-1">Leave blank to auto-detect any business domain from your description, or type your own.</p>
              </div>
            </div>

            {/* Model Selector */}
            <div>
              <label className="block text-xs font-semibold text-fg uppercase tracking-wider mb-1.5">
                Local Ollama Model
              </label>
              {availableModels.length > 0 ? (
                <div className="flex items-center gap-3">
                  <select
                    value={selectedModel}
                    onChange={(e) => setSelectedModel(e.target.value)}
                    className="flex-1 max-w-md px-3.5 py-2 rounded-lg border border-edge text-sm text-fg bg-surface focus:outline-none focus:ring-2 focus:ring-gold"
                  >
                    {availableModels.map((m) => (
                      <option key={m.name} value={m.name}>
                        {m.name} ({m.size_mb} MB)
                      </option>
                    ))}
                  </select>
                  <span className="text-xs text-muted">Lightweight models recommended for 8 GB RAM.</span>
                </div>
              ) : (
                <p className="text-xs text-muted">
                  {ollamaStatus.reachable
                    ? 'No local models found. Run `ollama pull qwen2.5-coder:1.5b`.'
                    : 'Ollama is offline. Model selection unavailable.'}
                </p>
              )}
            </div>

            {/* Requirements Description */}
            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-semibold text-fg uppercase tracking-wider">
                  Business Requirements Description <span className="text-rose-500">*</span>
                </label>
                <span className="text-xs text-muted">{description.length} characters</span>
              </div>
              <textarea
                rows={6}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Describe the software you need in natural English. E.g.: 'I need an inventory management system for a small retail store. It should track products, stock quantities, suppliers, purchase records, sales, and low-stock alerts. There should be an administrator and staff user.'"
                className="w-full px-3.5 py-2.5 rounded-lg border border-edge bg-surface text-sm text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent placeholder:text-muted font-sans"
              />
              <p className="text-xs text-muted mt-1">
                Be as specific or general as you like. The AI will extract modules, workflows, roles, and identify missing considerations.
              </p>
            </div>

            {/* Action Button */}
            <div className="flex items-center justify-end gap-3 pt-3 border-t border-edge">
              <button
                type="button"
                onClick={handleAnalyze}
                disabled={!description.trim() || description.trim().length < 10 || !ollamaStatus.reachable}
                className={`px-5 py-2.5 rounded-lg text-sm font-semibold flex items-center gap-2 transition-colors ${
                  !description.trim() || description.trim().length < 10 || !ollamaStatus.reachable
                    ? 'bg-edge text-muted cursor-not-allowed'
                    : 'bg-gold hover:bg-gold-light text-midnight shadow-xs'
                }`}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
                <span>Analyze Requirements</span>
              </button>
            </div>
          </div>
        </div>
      )}

      {/* STEP 2: ANALYZE */}
      {!loading && currentStep === 2 && project?.analysis && (
        <div className="flex flex-col gap-6">
          {/* Subheader bar */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-card p-4 rounded-xl border border-edge">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-gold/10 text-gold-light border border-edge">
                  Step 2 of 4
                </span>
                <span className="text-xs text-muted">
                  Model used: {project.model_used || selectedModel || 'local'}
                </span>
              </div>
              <h2 className="text-lg font-bold text-fg mt-1">
                {project.analysis.project_info.project_name}
              </h2>
            </div>

            <div className="flex items-center gap-2">
              {!isEditingRequirements ? (
                <button
                  type="button"
                  onClick={() => setIsEditingRequirements(true)}
                  className="px-3.5 py-1.5 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface transition-colors flex items-center gap-1.5"
                >
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                  <span>Edit Requirements</span>
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setEditedAnalysis(project.analysis);
                      setIsEditingRequirements(false);
                    }}
                    className="px-3 py-1.5 rounded-lg border border-edge text-xs font-medium text-muted hover:bg-surface"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveRequirementEdits}
                    className="px-3 py-1.5 rounded-lg bg-gold text-midnight text-xs font-semibold hover:bg-gold-light"
                  >
                    Save Changes
                  </button>
                </div>
              )}

              <button
                type="button"
                onClick={handleGenerateArchitecture}
                className="px-4 py-2 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold flex items-center gap-1.5 shadow-xs"
              >
                <span>Generate Architecture Proposal</span>
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>

          {/* Section A: Project Information */}
          <div className="bg-card p-5 rounded-xl border border-edge">
            <div className="flex items-center justify-between pb-3 border-b border-edge">
              <h3 className="text-sm font-bold text-fg uppercase tracking-wider flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-gold" />
                Project Information
              </h3>
              <span className="text-xs text-muted">Extracted Scope</span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
              <div className="p-3 rounded-lg bg-surface border border-edge">
                <span className="text-xs font-semibold text-muted uppercase">Category & Domain</span>
                <p className="text-sm font-semibold text-fg mt-0.5">
                  {project.analysis.project_info.category}
                </p>
                <p className="text-xs text-muted mt-0.5">
                  Domain: {project.analysis.project_info.domain || 'General Business'}
                </p>
              </div>

              <div className="p-3 rounded-lg bg-surface border border-edge md:col-span-2">
                <span className="text-xs font-semibold text-muted uppercase">Executive Summary</span>
                <p className="text-sm text-fg mt-0.5 leading-relaxed">
                  {project.analysis.project_info.description}
                </p>
              </div>

              <div className="p-3 rounded-lg bg-surface border border-edge md:col-span-2">
                <span className="text-xs font-semibold text-muted uppercase">Main Business Problem Solved</span>
                <p className="text-sm text-fg mt-0.5 leading-relaxed">
                  {project.analysis.project_info.main_problem}
                </p>
              </div>

              <div className="p-3 rounded-lg bg-surface border border-edge">
                <span className="text-xs font-semibold text-muted uppercase">Target User Personas</span>
                <div className="flex flex-wrap gap-1.5 mt-1.5">
                  {project.analysis.project_info.target_users.map((u, i) => (
                    <span key={i} className="text-xs px-2 py-0.5 bg-card border border-edge rounded text-fg font-medium">
                      {u}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Section B: Functional Requirements */}
          <div className="bg-card p-5 rounded-xl border border-edge flex flex-col gap-4">
            <div className="flex items-center justify-between pb-3 border-b border-edge">
              <h3 className="text-sm font-bold text-fg uppercase tracking-wider flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-emerald-600" />
                Functional Requirements Breakdown
              </h3>
              <span className="text-xs px-2 py-0.5 rounded bg-emerald-950/40 text-emerald-300 border border-emerald-800/60 font-medium">
                AI Decomposed
              </span>
            </div>

            {/* Explicit user-requested features vs inferred */}
            <div>
              <div className="flex items-center gap-2 mb-2">
                <span className="text-xs font-bold text-fg uppercase tracking-wider">
                  Explicitly Requested Features
                </span>
                <span className="text-xs px-2 py-0.2 rounded-full bg-gold/10 text-gold-light border border-edge font-medium">
                  User Provided
                </span>
              </div>
              <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {project.analysis.functional.requested_features.map((feat, i) => (
                  <li key={i} className="flex items-start gap-2 p-2.5 rounded bg-surface border border-edge text-xs text-fg">
                    <span className="text-gold font-bold shrink-0">✓</span>
                    <span>{feat}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Decomposed Software Modules */}
            <div>
              <h4 className="text-xs font-bold text-fg uppercase tracking-wider mb-2">
                Decomposed System Modules ({project.analysis.functional.modules.length})
              </h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {project.analysis.functional.modules.map((mod, i) => (
                  <div key={i} className="p-3.5 rounded-lg border border-edge bg-card hover:border-gold/30 transition-colors">
                    <div className="flex items-center justify-between mb-1">
                      <p className="text-sm font-bold text-fg">{mod.name}</p>
                      <span className="text-xs text-muted font-mono">Module #{i + 1}</span>
                    </div>
                    <p className="text-xs text-muted mb-2 leading-relaxed">{mod.description}</p>
                    <div className="flex flex-wrap gap-1">
                      {mod.features.map((f, fi) => (
                        <span key={fi} className="text-xs px-2 py-0.5 bg-surface text-fg rounded border border-edge">
                          {f}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Roles, Workflows, Alerts, Dashboards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
              <div className="p-3.5 rounded-lg bg-surface border border-edge">
                <span className="text-xs font-bold text-muted uppercase tracking-wider">
                  User Roles & Permissions
                </span>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {project.analysis.functional.user_roles.map((r, i) => (
                    <span key={i} className="text-xs px-2.5 py-1 bg-card border border-edge rounded font-semibold text-fg">
                      {r}
                    </span>
                  ))}
                </div>
              </div>

              <div className="p-3.5 rounded-lg bg-surface border border-edge">
                <span className="text-xs font-bold text-muted uppercase tracking-wider">
                  Notifications & Alerts
                </span>
                <ul className="mt-2 space-y-1">
                  {project.analysis.functional.notifications_and_alerts.map((alert, i) => (
                    <li key={i} className="text-xs text-fg flex items-start gap-1.5">
                      <span className="text-amber-500 shrink-0">⚠</span>
                      <span>{alert}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 rounded-lg bg-surface border border-edge sm:col-span-2">
                <span className="text-xs font-bold text-muted uppercase tracking-wider">
                  Core Business Workflows
                </span>
                <ol className="mt-2 space-y-1.5">
                  {project.analysis.functional.workflows.map((wf, i) => (
                    <li key={i} className="text-xs text-fg flex items-start gap-2">
                      <span className="w-5 h-5 rounded-full bg-edge text-fg flex items-center justify-center text-xs font-bold shrink-0">
                        {i + 1}
                      </span>
                      <span className="mt-0.5">{wf}</span>
                    </li>
                  ))}
                </ol>
              </div>

              <div className="p-3.5 rounded-lg bg-surface border border-edge sm:col-span-2">
                <span className="text-xs font-bold text-muted uppercase tracking-wider">
                  Reports & Dashboards
                </span>
                <div className="flex flex-wrap gap-2 mt-2">
                  {project.analysis.functional.reports_and_dashboards.map((rep, i) => (
                    <span key={i} className="text-xs px-2.5 py-1 bg-card border border-edge rounded text-fg">
                      📊 {rep}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Section C: Non-Functional Requirements */}
          <div className="bg-card p-5 rounded-xl border border-edge">
            <div className="flex items-center justify-between pb-3 border-b border-edge mb-4">
              <h3 className="text-sm font-bold text-fg uppercase tracking-wider flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-gold" />
                Non-Functional Requirements
              </h3>
              <span className="text-xs text-muted">Security, SLA & Performance</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              <div className="p-3 rounded-lg border border-edge bg-surface">
                <span className="text-xs font-bold text-fg uppercase">Security</span>
                <ul className="mt-1 space-y-1">
                  {project.analysis.non_functional.security.map((item, i) => (
                    <li key={i} className="text-xs text-muted">• {item}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3 rounded-lg border border-edge bg-surface">
                <span className="text-xs font-bold text-fg uppercase">Performance</span>
                <ul className="mt-1 space-y-1">
                  {project.analysis.non_functional.performance.map((item, i) => (
                    <li key={i} className="text-xs text-muted">• {item}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3 rounded-lg border border-edge bg-surface">
                <span className="text-xs font-bold text-fg uppercase">Scalability</span>
                <ul className="mt-1 space-y-1">
                  {project.analysis.non_functional.scalability.map((item, i) => (
                    <li key={i} className="text-xs text-muted">• {item}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3 rounded-lg border border-edge bg-surface">
                <span className="text-xs font-bold text-fg uppercase">Data Backup</span>
                <ul className="mt-1 space-y-1">
                  {project.analysis.non_functional.data_backup.map((item, i) => (
                    <li key={i} className="text-xs text-muted">• {item}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3 rounded-lg border border-edge bg-surface sm:col-span-2">
                <span className="text-xs font-bold text-fg uppercase">Usability</span>
                <ul className="mt-1 space-y-1">
                  {project.analysis.non_functional.usability.map((item, i) => (
                    <li key={i} className="text-xs text-muted">• {item}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Section D: Missing Information & Clarification Questions */}
          <div className="bg-amber-950/35 p-5 rounded-xl border border-amber-800/50">
            <div className="flex items-center justify-between pb-3 border-b border-amber-800/40 mb-4">
              <div className="flex items-center gap-2">
                <svg className="w-5 h-5 text-amber-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
                <h3 className="text-sm font-bold text-amber-200 uppercase tracking-wider">
                  Missing Information, Assumptions & Clarification Questions
                </h3>
              </div>
              <span className="text-xs px-2 py-0.5 rounded bg-amber-900/40 text-amber-300 font-semibold border border-amber-800/50">
                AI Flagged
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-3.5 bg-card rounded-lg border border-amber-800/50">
                <span className="text-xs font-bold text-amber-300 uppercase tracking-wider block mb-1.5">
                  Unclear Requirements
                </span>
                <ul className="space-y-1">
                  {project.analysis.missing_info.unclear_requirements.map((item, i) => (
                    <li key={i} className="text-xs text-fg flex items-start gap-1.5">
                      <span className="text-amber-400 shrink-0">•</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 bg-card rounded-lg border border-amber-800/50">
                <span className="text-xs font-bold text-amber-300 uppercase tracking-wider block mb-1.5">
                  Standard Missing Features Not Mentioned
                </span>
                <ul className="space-y-1">
                  {project.analysis.missing_info.missing_features.map((item, i) => (
                    <li key={i} className="text-xs text-fg flex items-start gap-1.5">
                      <span className="text-amber-400 shrink-0">•</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 bg-card rounded-lg border border-amber-800/50">
                <span className="text-xs font-bold text-amber-300 uppercase tracking-wider block mb-1.5">
                  AI Assumptions Made
                </span>
                <ul className="space-y-1">
                  {project.analysis.missing_info.assumptions.map((item, i) => (
                    <li key={i} className="text-xs text-fg flex items-start gap-1.5">
                      <span className="text-amber-400 shrink-0">•</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 bg-card rounded-lg border border-amber-800/50">
                <span className="text-xs font-bold text-amber-300 uppercase tracking-wider block mb-1.5">
                  Clarification Questions for User
                </span>
                <ul className="space-y-1">
                  {project.analysis.missing_info.clarification_questions.map((item, i) => (
                    <li key={i} className="text-xs text-fg flex items-start gap-1.5">
                      <span className="text-amber-400 shrink-0">?</span>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          {/* Footer action buttons */}
          <div className="flex items-center justify-between pt-4 border-t border-edge">
            <button
              type="button"
              onClick={() => setCurrentStep(1)}
              className="px-4 py-2 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface transition-colors"
            >
              ← Back to Describe
            </button>

            <button
              type="button"
              onClick={handleGenerateArchitecture}
              className="px-5 py-2.5 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-semibold flex items-center gap-2 shadow-xs transition-colors"
            >
              <span>Proceed to Architecture Proposal</span>
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3" />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* STEP 3: ARCHITECTURE */}
      {!loading && currentStep === 3 && project?.architecture && (
        <div className="flex flex-col gap-6">
          {/* Subheader bar */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-card p-4 rounded-xl border border-edge">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold px-2 py-0.5 rounded bg-gold/10 text-gold-light border border-edge">
                  Step 3 of 4
                </span>
                <span className="text-xs text-muted">Technical Architecture Plan</span>
              </div>
              <h2 className="text-lg font-bold text-fg mt-1">
                {project.project_name} — System Architecture
              </h2>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setCurrentStep(2)}
                className="px-3.5 py-1.5 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface"
              >
                View Requirements
              </button>

              {!isEditingArchitecture ? (
                <button
                  type="button"
                  onClick={() => setIsEditingArchitecture(true)}
                  className="px-3.5 py-1.5 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface transition-colors flex items-center gap-1.5"
                >
                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z" />
                  </svg>
                  <span>Edit Architecture</span>
                </button>
              ) : (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setEditedArchitecture(project.architecture);
                      setIsEditingArchitecture(false);
                    }}
                    className="px-3 py-1.5 rounded-lg border border-edge text-xs font-medium text-muted hover:bg-surface"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    onClick={handleSaveArchitectureEdits}
                    className="px-3 py-1.5 rounded-lg bg-gold text-midnight text-xs font-semibold hover:bg-gold-light"
                  >
                    Save Changes
                  </button>
                </div>
              )}

              <button
                type="button"
                onClick={() => setCurrentStep(4)}
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-1.5 shadow-xs"
              >
                <span>Proceed to Human Approval</span>
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                </svg>
              </button>
            </div>
          </div>

          {/* Architecture Edit Form (visible when isEditingArchitecture is true) */}
          {isEditingArchitecture && editedArchitecture && (
            <div className="bg-card p-5 rounded-xl border border-edge shadow-xs space-y-4">
              <div className="flex items-center justify-between pb-2 border-b border-edge">
                <h3 className="text-xs font-bold text-gold-light uppercase tracking-wider">
                  Edit Technical Architecture Specifications
                </h3>
                <span className="text-xs text-muted">Modify technical recommendations</span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div>
                  <label className="block font-semibold text-fg mb-1">Frontend Technology</label>
                  <input
                    type="text"
                    value={editedArchitecture.frontend_technology}
                    onChange={(e) =>
                      setEditedArchitecture({ ...editedArchitecture, frontend_technology: e.target.value })
                    }
                    className="w-full p-2 border rounded border-edge bg-surface text-fg"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-fg mb-1">Backend Technology</label>
                  <input
                    type="text"
                    value={editedArchitecture.backend_technology}
                    onChange={(e) =>
                      setEditedArchitecture({ ...editedArchitecture, backend_technology: e.target.value })
                    }
                    className="w-full p-2 border rounded border-edge bg-surface text-fg"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-fg mb-1">Database Recommendation</label>
                  <input
                    type="text"
                    value={editedArchitecture.database_recommendation}
                    onChange={(e) =>
                      setEditedArchitecture({ ...editedArchitecture, database_recommendation: e.target.value })
                    }
                    className="w-full p-2 border rounded border-edge bg-surface text-fg"
                  />
                </div>
                <div>
                  <label className="block font-semibold text-fg mb-1">AI Integration</label>
                  <input
                    type="text"
                    value={editedArchitecture.ai_integration}
                    onChange={(e) =>
                      setEditedArchitecture({ ...editedArchitecture, ai_integration: e.target.value })
                    }
                    className="w-full p-2 border rounded border-edge bg-surface text-fg"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-fg mb-1">API Route Structure</label>
                  <textarea
                    rows={2}
                    value={editedArchitecture.api_structure}
                    onChange={(e) =>
                      setEditedArchitecture({ ...editedArchitecture, api_structure: e.target.value })
                    }
                    className="w-full p-2 border rounded border-edge bg-surface text-fg font-mono text-xs"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block font-semibold text-fg mb-1">Authentication Approach</label>
                  <input
                    type="text"
                    value={editedArchitecture.auth_approach}
                    onChange={(e) =>
                      setEditedArchitecture({ ...editedArchitecture, auth_approach: e.target.value })
                    }
                    className="w-full p-2 border rounded border-edge bg-surface text-fg"
                  />
                </div>
              </div>
            </div>
          )}

          {/* Core Tech Stack Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
            <div className="p-4 rounded-xl bg-card border border-edge">
              <span className="text-xs font-bold text-muted uppercase">Frontend</span>
              <p className="text-sm font-bold text-fg mt-1">
                {project.architecture.frontend_technology}
              </p>
              <p className="text-xs text-muted mt-0.5">Component UI & Client State</p>
            </div>

            <div className="p-4 rounded-xl bg-card border border-edge">
              <span className="text-xs font-bold text-muted uppercase">Backend API</span>
              <p className="text-sm font-bold text-fg mt-1">
                {project.architecture.backend_technology}
              </p>
              <p className="text-xs text-muted mt-0.5">FastAPI Async Controllers</p>
            </div>

            <div className="p-4 rounded-xl bg-card border border-edge">
              <span className="text-xs font-bold text-muted uppercase">Database</span>
              <p className="text-sm font-bold text-fg mt-1">
                {project.architecture.database_recommendation}
              </p>
              <p className="text-xs text-muted mt-0.5">Document Storage</p>
            </div>

            <div className="p-4 rounded-xl bg-card border border-edge">
              <span className="text-xs font-bold text-muted uppercase">AI Integration</span>
              <p className="text-sm font-bold text-fg mt-1">
                {project.architecture.ai_integration}
              </p>
              <p className="text-xs text-muted mt-0.5">Local-First Ollama</p>
            </div>
          </div>

          {/* API Structure & Auth Approach */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-card p-5 rounded-xl border border-edge">
              <h3 className="text-xs font-bold text-fg uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-gold" />
                API Route Organization
              </h3>
              <p className="text-xs text-fg font-mono bg-surface p-3 rounded-lg border border-edge leading-relaxed whitespace-pre-wrap">
                {project.architecture.api_structure}
              </p>
            </div>

            <div className="bg-card p-5 rounded-xl border border-edge">
              <h3 className="text-xs font-bold text-fg uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <span className="w-2 h-2 rounded-full bg-gold" />
                Authentication & Authorization
              </h3>
              <p className="text-xs text-fg font-mono bg-surface p-3 rounded-lg border border-edge leading-relaxed whitespace-pre-wrap">
                {project.architecture.auth_approach}
              </p>
            </div>
          </div>

          {/* Database Entities & Relationships */}
          <div className="bg-card p-5 rounded-xl border border-edge">
            <div className="flex items-center justify-between pb-3 border-b border-edge mb-4">
              <div>
                <h3 className="text-sm font-bold text-fg uppercase tracking-wider">
                  Database Entities & Schema Models ({project.architecture.database_entities.length})
                </h3>
                <p className="text-xs text-muted mt-0.5">
                  Entity definitions, field types, constraints, and relational associations.
                </p>
              </div>
              <span className="text-xs px-2 py-0.5 rounded bg-surface text-muted border border-edge font-mono">
                {project.architecture.database_recommendation}
              </span>
            </div>

            <div className="grid grid-cols-1 gap-4">
              {project.architecture.database_entities.map((ent, idx) => (
                <div key={idx} className="p-4 rounded-lg border border-edge bg-surface">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 mb-2">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-gold-light font-mono">{ent.name}</span>
                      <span className="text-xs text-muted">— {ent.description}</span>
                    </div>
                    {ent.relationships?.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {ent.relationships.map((rel, ri) => (
                          <span key={ri} className="text-xs px-2 py-0.5 bg-gold/10 text-gold-light border border-edge rounded">
                            {rel}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Fields table */}
                  <div className="overflow-x-auto mt-2">
                    <table className="w-full text-left text-xs border border-edge rounded bg-card">
                      <thead className="bg-surface text-muted border-b border-edge">
                        <tr>
                          <th className="py-2 px-3 font-semibold">Field</th>
                          <th className="py-2 px-3 font-semibold">Type</th>
                          <th className="py-2 px-3 font-semibold">Required</th>
                          <th className="py-2 px-3 font-semibold">Description</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-edge font-mono text-fg">
                        {ent.fields.map((f, fi) => (
                          <tr key={fi} className="hover:bg-surface">
                            <td className="py-1.5 px-3 font-semibold text-fg">{f.name}</td>
                            <td className="py-1.5 px-3 text-gold-light">{f.field_type}</td>
                            <td className="py-1.5 px-3">
                              {f.required ? (
                                <span className="text-emerald-400 font-semibold">Yes</span>
                              ) : (
                                <span className="text-muted">Optional</span>
                              )}
                            </td>
                            <td className="py-1.5 px-3 font-sans text-muted">{f.description}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Folder Structure & Development Considerations */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-card p-5 rounded-xl border border-edge">
              <h3 className="text-xs font-bold text-fg uppercase tracking-wider mb-2">
                Suggested Project Folder Structure
              </h3>
              <div className="bg-slate-900 text-slate-200 p-3.5 rounded-lg font-mono text-xs overflow-x-auto space-y-1">
                {project.architecture.suggested_folder_structure.map((folder, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <span className="text-gold">📁</span>
                    <span>{folder}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-card p-5 rounded-xl border border-edge">
              <h3 className="text-xs font-bold text-fg uppercase tracking-wider mb-2">
                Development Considerations & Local-First Notes
              </h3>
              <ul className="space-y-2 mt-2">
                {project.architecture.development_considerations.map((note, i) => (
                  <li key={i} className="text-xs text-fg flex items-start gap-2 bg-surface p-2.5 rounded border border-edge">
                    <span className="text-gold font-bold shrink-0">ℹ</span>
                    <span>{note}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Footer action buttons */}
          <div className="flex items-center justify-between pt-4 border-t border-edge">
            <button
              type="button"
              onClick={() => setCurrentStep(2)}
              className="px-4 py-2 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface"
            >
              ← Back to Requirements
            </button>

            <button
              type="button"
              onClick={() => setCurrentStep(4)}
              className="px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold flex items-center gap-2 shadow-xs transition-colors"
            >
              <span>Proceed to Final Review & Approval</span>
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M14 5l7 7m0 0l-7 7m7-7H3" />
              </svg>
            </button>
          </div>
        </div>
      )}

      {/* STEP 4: REVIEW & APPROVE */}
      {!loading && currentStep === 4 && project && (
        <div className="flex flex-col gap-6">
          {/* Status banner */}
          <div
            className={`p-5 rounded-xl border flex flex-col sm:flex-row sm:items-center justify-between gap-4 ${
              project.approval_status === 'approved'
                ? 'bg-emerald-950/40 border-emerald-800/60 text-emerald-200'
                : 'bg-card border-edge text-fg'
            }`}
          >
            <div>
              <div className="flex items-center gap-2">
                <span
                  className={`text-xs px-2.5 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                    project.approval_status === 'approved'
                      ? 'bg-emerald-600 text-white'
                      : 'bg-gold text-midnight'
                  }`}
                >
                  {project.approval_status === 'approved' ? '✓ Plan Approved' : 'Step 4 of 4: Review & Sign-Off'}
                </span>
                <span className="text-xs text-muted font-mono">Plan ID: {project.id}</span>
              </div>
              <h2 className="text-xl font-bold mt-1.5">{project.project_name}</h2>
              <p className="text-xs text-muted mt-0.5">
                {project.approval_status === 'approved'
                  ? 'This architecture plan is approved and ready for Phase 3 Code Generation.'
                  : 'Review the technical architecture before providing explicit human approval.'}
              </p>
            </div>

            {project.approval_status === 'approved' ? (
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleGenerateSoftware}
                  className="px-5 py-2.5 rounded-lg bg-gold hover:bg-gold-light text-midnight text-xs font-bold flex items-center gap-2 shadow-xs transition-colors"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                    <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
                  </svg>
                  <span>GENERATE SOFTWARE</span>
                </button>
                <button
                  type="button"
                  onClick={() => onNavigate('projects')}
                  className="px-3.5 py-2.5 rounded-lg bg-surface hover:bg-edge text-fg text-xs font-semibold"
                >
                  All Projects
                </button>
              </div>
            ) : (
              <button
                type="button"
                onClick={handleApprove}
                disabled={approving}
                className="px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-sm font-semibold flex items-center gap-2 shadow-xs transition-colors shrink-0"
              >
                {approving ? (
                  <>
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Approving...</span>
                  </>
                ) : (
                  <>
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                    <span>Approve Project Plan</span>
                  </>
                )}
              </button>
            )}
          </div>

          {/* Approval Sign-off Box if not yet approved */}
          {project.approval_status !== 'approved' && (
            <div className="bg-surface p-5 rounded-xl border border-edge flex flex-col gap-3">
              <label className="text-xs font-bold text-fg uppercase tracking-wider">
                Approval Notes / Requirements Sign-Off (Optional)
              </label>
              <textarea
                rows={2}
                value={approvalNotes}
                onChange={(e) => setApprovalNotes(e.target.value)}
                placeholder="e.g. Approved by Lead Architect. Proceed to Phase 3 code generation with MongoDB and React."
                className="w-full px-3 py-2 rounded-lg border border-edge text-xs text-fg bg-card focus:outline-none focus:ring-2 focus:ring-emerald-600"
              />
              <div className="flex items-center justify-between text-xs text-muted">
                <span>The user retains full control. Plans are never approved automatically.</span>
                <button
                  type="button"
                  onClick={handleApprove}
                  disabled={approving}
                  className="px-4 py-2 rounded-lg bg-emerald-600 text-white font-semibold hover:bg-emerald-700 text-xs"
                >
                  Confirm & Lock Plan
                </button>
              </div>
            </div>
          )}

          {/* Tab Navigation for Reviewing full details */}
          <div className="bg-card rounded-xl border border-edge overflow-hidden">
            <div className="flex border-b border-edge bg-surface px-3 pt-2 gap-2 text-xs font-semibold">
              <button
                type="button"
                onClick={() => setActiveTab('summary')}
                className={`px-4 py-2 border-b-2 transition-colors ${
                  activeTab === 'summary'
                    ? 'border-gold text-gold bg-card rounded-t'
                    : 'border-transparent text-muted hover:text-fg'
                }`}
              >
                Executive Summary
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('requirements')}
                className={`px-4 py-2 border-b-2 transition-colors ${
                  activeTab === 'requirements'
                    ? 'border-gold text-gold bg-card rounded-t'
                    : 'border-transparent text-muted hover:text-fg'
                }`}
              >
                Requirements Specification
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('architecture')}
                className={`px-4 py-2 border-b-2 transition-colors ${
                  activeTab === 'architecture'
                    ? 'border-gold text-gold bg-card rounded-t'
                    : 'border-transparent text-muted hover:text-fg'
                }`}
              >
                Architecture Specification
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('json')}
                className={`px-4 py-2 border-b-2 transition-colors ${
                  activeTab === 'json'
                    ? 'border-gold text-gold bg-card rounded-t'
                    : 'border-transparent text-muted hover:text-fg'
                }`}
              >
                Raw JSON Plan
              </button>
            </div>

            <div className="p-6">
              {/* TAB: SUMMARY */}
              {activeTab === 'summary' && (
                <div className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-surface border border-edge">
                      <h4 className="text-xs font-bold text-muted uppercase">Original Description</h4>
                      <p className="text-xs text-fg mt-1 italic">
                        "{project.original_description}"
                      </p>
                    </div>

                    <div className="p-4 rounded-lg bg-surface border border-edge">
                      <h4 className="text-xs font-bold text-muted uppercase">Selected Technology Stack</h4>
                      <ul className="text-xs text-fg mt-1 space-y-1">
                        <li><strong>Frontend:</strong> {project.architecture?.frontend_technology}</li>
                        <li><strong>Backend:</strong> {project.architecture?.backend_technology}</li>
                        <li><strong>Database:</strong> {project.architecture?.database_recommendation}</li>
                        <li><strong>AI Engine:</strong> {project.architecture?.ai_integration}</li>
                      </ul>
                    </div>
                  </div>

                  <div>
                    <h4 className="text-xs font-bold text-muted uppercase mb-2">Scope Checklist</h4>
                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs text-fg">
                      <div className="p-3 rounded border border-emerald-800/60 bg-emerald-950/40 flex items-center gap-2">
                        <span className="text-emerald-400 font-bold">✓</span>
                        <span>{project.analysis?.functional.modules.length || 0} Modules Defined</span>
                      </div>
                      <div className="p-3 rounded border border-emerald-800/60 bg-emerald-950/40 flex items-center gap-2">
                        <span className="text-emerald-400 font-bold">✓</span>
                        <span>{project.architecture?.database_entities.length || 0} DB Entities Mapped</span>
                      </div>
                      <div className="p-3 rounded border border-emerald-800/60 bg-emerald-950/40 flex items-center gap-2">
                        <span className="text-emerald-400 font-bold">✓</span>
                        <span>{project.analysis?.functional.user_roles.length || 0} Roles Configured</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* TAB: REQUIREMENTS */}
              {activeTab === 'requirements' && (
                <div className="space-y-4 text-xs">
                  <div>
                    <h4 className="font-bold text-fg text-sm mb-1">Functional Modules</h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {project.analysis?.functional.modules.map((m, i) => (
                        <div key={i} className="p-3 border border-edge rounded bg-surface">
                          <p className="font-bold text-fg">{m.name}</p>
                          <p className="text-muted mt-0.5">{m.description}</p>
                          <p className="text-muted mt-1 text-[11px]">
                            Features: {m.features.join(', ')}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h4 className="font-bold text-fg text-sm mb-1">Workflows</h4>
                    <ol className="list-decimal pl-5 space-y-1 text-fg">
                      {project.analysis?.functional.workflows.map((wf, i) => (
                        <li key={i}>{wf}</li>
                      ))}
                    </ol>
                  </div>
                </div>
              )}

              {/* TAB: ARCHITECTURE */}
              {activeTab === 'architecture' && (
                <div className="space-y-4 text-xs">
                  <div>
                    <h4 className="font-bold text-fg text-sm mb-1">Database Entities</h4>
                    <div className="grid grid-cols-1 gap-2">
                      {project.architecture?.database_entities.map((e, i) => (
                        <div key={i} className="p-3 border border-edge rounded bg-surface">
                          <p className="font-bold text-fg font-mono">{e.name}</p>
                          <p className="text-muted mt-0.5">{e.description}</p>
                          <p className="text-muted mt-1 text-[11px]">
                            Fields: {e.fields.map((f) => `${f.name} (${f.field_type})`).join(', ')}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h4 className="font-bold text-fg text-sm mb-1">API Structure</h4>
                    <pre className="p-3 bg-slate-900 text-slate-200 rounded font-mono text-xs overflow-x-auto">
                      {project.architecture?.api_structure}
                    </pre>
                  </div>
                </div>
              )}

              {/* TAB: RAW JSON */}
              {activeTab === 'json' && (
                <div className="relative">
                  <pre className="p-4 bg-slate-900 text-emerald-400 rounded-lg text-xs font-mono overflow-x-auto max-h-96">
                    {JSON.stringify(project, null, 2)}
                  </pre>
                </div>
              )}
            </div>
          </div>

          {/* Bottom navigation */}
          <div className="flex items-center justify-between pt-4 border-t border-edge">
            <button
              type="button"
              onClick={() => setCurrentStep(3)}
              className="px-4 py-2 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface"
            >
              ← Back to Architecture
            </button>

            <button
              type="button"
              onClick={() => {
                setProject(null);
                setProjectName('');
                setDescription('');
                setCurrentStep(1);
              }}
              className="px-4 py-2 rounded-lg border border-edge text-xs font-semibold text-fg hover:bg-surface"
            >
              + Create Another Software Plan
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
