/**
 * BizForge AI – Root application component.
 * Phase 9: Wrapped with AuthProvider; unauthenticated users see Login/Register.
 */
import { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { MainLayout } from './layouts/MainLayout';
import { DashboardPage } from './pages/DashboardPage';
import { CreateSoftwarePage } from './pages/CreateSoftwarePage';
import { ProjectsPage } from './pages/ProjectsPage';
import { ModelsPage } from './pages/ModelsPage';
import { GenerationPage } from './pages/GenerationPage';
import { GeneratedProjectsPage } from './pages/GeneratedProjectsPage';
import { SettingsPage } from './pages/SettingsPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ProfilePage } from './pages/ProfilePage';
import { useBackendStatus } from './hooks/useBackendStatus';

const PAGE_TITLES = {
  dashboard:  'Dashboard',
  forge:      'Create New Software',
  projects:   'Project Plans',
  generated:  'Generated Applications',
  generation: 'Code Generation Engine',
  models:     'AI Models',
  settings:   'Settings',
  profile:    'My Profile & Security',
};

function PlaceholderPage({ title }) {
  return (
    <div className="max-w-2xl mx-auto text-center py-20">
      <div className="w-12 h-12 rounded-lg bg-surface border border-edge flex items-center justify-center mx-auto mb-4">
        <svg className="w-5 h-5 text-muted" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
        </svg>
      </div>
      <h2 className="text-lg font-semibold text-fg">{title}</h2>
      <p className="text-sm text-muted mt-2">
        This feature is planned for a future phase. Stay tuned.
      </p>
    </div>
  );
}

/** Auth gate + loading splash */
function AuthGate({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const [showRegister, setShowRegister] = useState(false);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-midnight">
        <div className="text-center">
          <div className="w-10 h-10 rounded-lg bg-gold flex items-center justify-center mx-auto mb-3">
            <svg className="w-5 h-5 text-midnight animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z"/>
            </svg>
          </div>
          <p className="text-sm text-muted font-medium">Loading BizForge AI…</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return showRegister
      ? <RegisterPage onSwitchToLogin={() => setShowRegister(false)} />
      : <LoginPage onSwitchToRegister={() => setShowRegister(true)} />;
  }

  return children;
}

function AppInner() {
  const [activePage, setActivePage] = useState('dashboard');
  const [selectedProjectId, setSelectedProjectId] = useState(null);
  const [activeGenerationId, setActiveGenerationId] = useState(null);
  const [activeInspectSlug, setActiveInspectSlug] = useState(null);
  const { backendStatus, ollamaStatus, modelsStatus, refresh } = useBackendStatus();

  const isRefreshing =
    backendStatus.loading || ollamaStatus.loading || modelsStatus.loading;

  function handleOpenProject(projectId) {
    setSelectedProjectId(projectId);
    setActivePage('forge');
  }

  function handleNewProject() {
    setSelectedProjectId(null);
    setActivePage('forge');
  }

  function handleStartGeneration(jobId) {
    setActiveGenerationId(jobId);
    setActiveInspectSlug(null);
    setActivePage('generation');
  }

  function handleInspectProject(slug) {
    setActiveInspectSlug(slug);
    setActiveGenerationId(null);
    setActivePage('generation');
  }

  function handleNavigate(page) {
    if (page === 'forge') {
      setSelectedProjectId(null);
    }
    setActivePage(page);
  }

  function renderPage() {
    switch (activePage) {
      case 'dashboard':
        return (
          <DashboardPage
            backendStatus={backendStatus}
            ollamaStatus={ollamaStatus}
            modelsStatus={modelsStatus}
            onNavigate={handleNavigate}
            onOpenProject={handleOpenProject}
          />
        );
      case 'forge':
        return (
          <CreateSoftwarePage
            initialProjectId={selectedProjectId}
            ollamaStatus={ollamaStatus}
            onNavigate={handleNavigate}
            onStartGeneration={handleStartGeneration}
          />
        );
      case 'projects':
        return (
          <ProjectsPage
            onOpenProject={handleOpenProject}
            onNewProject={handleNewProject}
          />
        );
      case 'generated':
        return (
          <GeneratedProjectsPage
            onInspectProject={handleInspectProject}
            onNewProject={handleNewProject}
          />
        );
      case 'generation':
        return (
          <GenerationPage
            generationId={activeGenerationId}
            projectSlug={activeInspectSlug}
            onBackToProjects={() => setActivePage('generated')}
          />
        );
      case 'models':
        return (
          <ModelsPage
            ollamaStatus={ollamaStatus}
            modelsStatus={modelsStatus}
            onRefresh={refresh}
          />
        );
      case 'settings':
        return (
          <SettingsPage
            ollamaStatus={ollamaStatus}
            modelsStatus={modelsStatus}
            onRefresh={refresh}
          />
        );
      case 'profile':
        return <ProfilePage />;
      default:
        return <PlaceholderPage title={PAGE_TITLES[activePage] || activePage} />;
    }
  }

  return (
    <MainLayout
      activePage={activePage}
      onNavigate={handleNavigate}
      pageTitle={PAGE_TITLES[activePage] || activePage}
      onRefresh={refresh}
      refreshing={isRefreshing}
      backendStatus={backendStatus}
      ollamaStatus={ollamaStatus}
    >
      {renderPage()}
    </MainLayout>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AuthGate>
        <AppInner />
      </AuthGate>
    </AuthProvider>
  );
}
