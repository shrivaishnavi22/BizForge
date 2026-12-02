/**
 * MainLayout — wraps all pages with the sidebar + topbar shell.
 * Provides a professional SaaS-style app frame with responsive sidebar.
 */
import { useState } from 'react';
import { Sidebar } from '../components/Sidebar';
import { Topbar } from '../components/Topbar';

export function MainLayout({ activePage, onNavigate, pageTitle, onRefresh, refreshing, backendStatus, ollamaStatus, children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  return (
    <div className="flex min-h-screen bg-midnight font-sans">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-20 bg-black/40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <div
        className={`fixed inset-y-0 left-0 z-30 lg:static lg:z-auto transition-transform duration-200 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <Sidebar
          activePage={activePage}
          onNavigate={(page) => {
            onNavigate(page);
            setSidebarOpen(false);
          }}
        />
      </div>

      {/* Main content area */}
      <div className="flex-1 flex flex-col min-w-0">
        <Topbar
          title={pageTitle}
          onRefresh={onRefresh}
          refreshing={refreshing}
          onMenuClick={() => setSidebarOpen(true)}
          onNavigate={onNavigate}
          backendStatus={backendStatus}
          ollamaStatus={ollamaStatus}
        />
        <main className="flex-1 overflow-auto p-6">
          <div className="max-w-6xl mx-auto">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}
