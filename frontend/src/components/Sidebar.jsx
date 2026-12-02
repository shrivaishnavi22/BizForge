/**
 * Sidebar – left navigation panel.
 * Phase 9: Shows logged-in user info at bottom; Profile nav item added.
 */

import { useAuth } from '../context/AuthContext';

const NAV_SECTIONS = [
  {
    label: 'Main',
    items: [
      {
        id: 'dashboard',
        label: 'Dashboard',
        icon: (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6" />
          </svg>
        ),
      },
      {
        id: 'forge',
        label: 'Create Software',
        icon: (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 4v16m8-8H4" />
          </svg>
        ),
      },
    ],
  },
  {
    label: 'Workspace',
    items: [
      {
        id: 'projects',
        label: 'Project Plans',
        icon: (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        ),
      },
      {
        id: 'generated',
        label: 'Generated Apps',
        icon: (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M8 9l3 3-3 3m5 0h3M5 20h14a2 2 0 002-2V6a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
          </svg>
        ),
      },
      {
        id: 'models',
        label: 'AI Models',
        icon: (
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
          </svg>
        ),
      },
    ],
  },
];

const BOTTOM_ITEMS = [
  {
    id: 'profile',
    label: 'Profile & Security',
    icon: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
      </svg>
    ),
  },
  {
    id: 'settings',
    label: 'Settings',
    icon: (
      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
        <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
      </svg>
    ),
  },
];

function NavButton({ id, label, icon, active, onClick }) {
  return (
    <button
      key={id}
      onClick={() => onClick(id)}
      className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
        active
          ? 'bg-gold text-midnight shadow-sm'
          : 'text-muted hover:bg-surface hover:text-fg'
      }`}
    >
      <span className={active ? 'text-midnight' : 'text-muted'}>{icon}</span>
      <span>{label}</span>
    </button>
  );
}

export function Sidebar({ activePage, onNavigate }) {
  const { user, logout } = useAuth();

  const roleBadgeColor =
    user?.role === 'admin' ? 'bg-amber-500' :
    user?.role === 'manager' ? 'bg-purple-500' : 'bg-edge';

  return (
    <aside className="w-60 shrink-0 bg-sidebar text-muted flex flex-col h-full min-h-screen border-r border-edge">
      {/* Brand Header */}
      <div className="px-4 py-4 border-b border-edge">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-lg bg-gold flex items-center justify-center shadow-sm flex-shrink-0">
            <svg className="w-4 h-4 text-midnight" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <div className="leading-none min-w-0">
            <p className="text-fg text-sm font-bold tracking-tight">BizForge AI</p>
            <p className="text-muted text-[11px] mt-0.5">Software Factory</p>
          </div>
        </div>
      </div>

      {/* Navigation Sections */}
      <nav className="flex-1 px-3 py-4 flex flex-col gap-5 overflow-y-auto">
        {NAV_SECTIONS.map((section) => (
          <div key={section.label}>
            <p className="text-[10px] font-semibold uppercase tracking-widest text-muted px-3 mb-1.5">
              {section.label}
            </p>
            <div className="flex flex-col gap-0.5">
              {section.items.map(({ id, label, icon }) => (
                <NavButton
                  key={id}
                  id={id}
                  label={label}
                  icon={icon}
                  active={activePage === id}
                  onClick={onNavigate}
                />
              ))}
            </div>
          </div>
        ))}
      </nav>

      {/* Bottom: Profile + Settings + Version + User panel */}
      <div className="px-3 py-3 border-t border-edge flex flex-col gap-0.5">
        {BOTTOM_ITEMS.map(({ id, label, icon }) => (
          <NavButton
            key={id}
            id={id}
            label={label}
            icon={icon}
            active={activePage === id}
            onClick={onNavigate}
          />
        ))}

        {/* Logged-in user panel */}
        {user && (
          <div className="mt-3 px-3 py-2.5 rounded-lg bg-surface border border-edge">
            <div className="flex items-center gap-2 min-w-0">
              <div className="w-7 h-7 rounded-full bg-gold flex items-center justify-center flex-shrink-0">
                <span className="text-midnight text-[11px] font-bold uppercase">
                  {(user.full_name || user.email || 'U')[0]}
                </span>
              </div>
              <div className="min-w-0 flex-1">
                <p className="text-xs font-medium text-fg truncate">
                  {user.full_name || 'User'}
                </p>
                <p className="text-[10px] text-muted truncate">{user.email}</p>
              </div>
              <span className={`text-[9px] font-bold uppercase px-1.5 py-0.5 rounded ${roleBadgeColor} text-white flex-shrink-0`}>
                {user.role || 'user'}
              </span>
            </div>
            <button
              onClick={logout}
              className="mt-2 w-full flex items-center gap-1.5 text-[11px] text-muted hover:text-red-400 transition-colors"
            >
              <svg className="w-3 h-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
              Sign out
            </button>
          </div>
        )}

        <div className="mt-2 px-3 flex items-center justify-between">
          <span className="text-[10px] text-muted">Phase 9 Active</span>
          <span className="text-[10px] font-mono text-muted bg-surface px-1.5 py-0.5 rounded border border-edge">
            v0.9.0
          </span>
        </div>
      </div>
    </aside>
  );
}
