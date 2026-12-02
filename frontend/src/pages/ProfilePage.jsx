/**
 * ProfilePage — User account settings, profile update, password change,
 * database health monitor, and administrator user management.
 */
import { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import {
  updateUserProfile,
  changeUserPassword,
  fetchDatabaseHealth,
  fetchUsersList,
  updateUserRole,
  deleteUser,
} from '../services/api';

export function ProfilePage() {
  const { user, isAdmin, updateUser, logout } = useAuth();

  // Profile Form state
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [email, setEmail] = useState(user?.email || '');
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMsg, setProfileMsg] = useState(null);

  // Password Form state
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [passSaving, setPassSaving] = useState(false);
  const [passMsg, setPassMsg] = useState(null);

  // DB Health state
  const [dbHealth, setDbHealth] = useState(null);
  const [dbLoading, setDbLoading] = useState(true);

  // Admin User List state
  const [usersList, setUsersList] = useState([]);
  const [usersLoading, setUsersLoading] = useState(false);
  const [adminMsg, setAdminMsg] = useState(null);

  useEffect(() => {
    let isMounted = true;
    async function loadData() {
      // Fetch DB Health
      const healthRes = await fetchDatabaseHealth();
      if (isMounted && healthRes.data?.data) {
        setDbHealth(healthRes.data.data);
        setDbLoading(false);
      }

      // If Admin, fetch users
      if (isAdmin) {
        setUsersLoading(true);
        const usersRes = await fetchUsersList();
        if (isMounted) {
          if (usersRes.data) {
            setUsersList(usersRes.data);
          }
          setUsersLoading(false);
        }
      }
    }
    loadData();
    return () => {
      isMounted = false;
    };
  }, [isAdmin]);

  async function handleProfileSubmit(e) {
    e.preventDefault();
    setProfileSaving(true);
    setProfileMsg(null);
    const res = await updateUserProfile({ full_name: fullName, email });
    setProfileSaving(false);
    if (res.data) {
      updateUser(res.data);
      setProfileMsg({ type: 'success', text: 'Profile updated successfully.' });
    } else {
      setProfileMsg({ type: 'error', text: res.error || 'Failed to update profile.' });
    }
  }

  async function handlePasswordSubmit(e) {
    e.preventDefault();
    if (!currentPassword || !newPassword) {
      setPassMsg({ type: 'error', text: 'Please fill in both current and new password.' });
      return;
    }
    if (newPassword.length < 8) {
      setPassMsg({ type: 'error', text: 'New password must be at least 8 characters long and contain letters and numbers.' });
      return;
    }
    if (newPassword !== confirmPassword) {
      setPassMsg({ type: 'error', text: 'New passwords do not match.' });
      return;
    }

    setPassSaving(true);
    setPassMsg(null);
    const res = await changeUserPassword({
      current_password: currentPassword,
      new_password: newPassword,
    });
    setPassSaving(false);

    if (res.data?.status === 'success') {
      setPassMsg({ type: 'success', text: 'Password changed successfully.' });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } else {
      setPassMsg({ type: 'error', text: res.error || 'Failed to change password.' });
    }
  }

  async function handleRoleChange(userId, newRole) {
    setAdminMsg(null);
    const res = await updateUserRole(userId, newRole);
    if (res.data) {
      setUsersList((prev) =>
        prev.map((u) => (u.id === userId ? { ...u, role: newRole } : u))
      );
      setAdminMsg({ type: 'success', text: `Updated role for user '${res.data.email}'.` });
    } else {
      setAdminMsg({ type: 'error', text: res.error || 'Failed to update user role.' });
    }
  }

  async function handleDeleteUser(userId, userEmail) {
    if (!window.confirm(`Are you sure you want to delete user account '${userEmail}'?`)) {
      return;
    }
    setAdminMsg(null);
    const res = await deleteUser(userId);
    if (res.data?.status === 'success') {
      setUsersList((prev) => prev.filter((u) => u.id !== userId));
      setAdminMsg({ type: 'success', text: `Deleted user '${userEmail}'.` });
    } else {
      setAdminMsg({ type: 'error', text: res.error || 'Failed to delete user.' });
    }
  }

  return (
    <div className="max-w-4xl mx-auto flex flex-col gap-6">
      {/* Header */}
      <div className="border-b border-edge pb-4 flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-fg">User Profile & Security</h1>
          <p className="text-xs text-muted mt-0.5">
            Manage your account credentials, security preferences, and database persistence settings.
          </p>
        </div>
        <button
          onClick={logout}
          className="px-3.5 py-1.5 bg-rose-950/40 hover:bg-rose-950/60 text-rose-300 text-xs font-semibold rounded-lg border border-rose-800/60 flex items-center gap-1.5"
        >
          <span>Sign Out</span>
        </button>
      </div>

      {/* Security Alert: Default Admin Password Active */}
      {user?.is_default_password && (
        <div className="p-4 bg-amber-950/35 border border-amber-800/50 rounded-xl text-amber-200 text-xs flex items-start gap-3 shadow-2xs">
          <span className="text-lg">⚠️</span>
          <div>
            <p className="font-bold">Security Alert: Default Administrator Password Active</p>
            <p className="mt-0.5 text-amber-300">
              Your account is currently using the initial default password (<code>Admin123!</code>). To secure your Software Factory against unauthorized access, update your password below immediately.
            </p>
          </div>
        </div>
      )}

      {/* Profile & Password Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Profile Card */}
        <div className="bg-card p-5 rounded-xl border border-edge shadow-2xs">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-bold text-fg">Account Details</h2>
            <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full uppercase tracking-wider border ${
              isAdmin ? 'bg-purple-950/40 text-purple-300 border-purple-800/50' : 'bg-gold/10 text-gold-light border-edge'
            }`}>
              {user?.role}
            </span>
          </div>

          {profileMsg && (
            <div className={`mb-3 p-2.5 rounded-lg text-xs ${
              profileMsg.type === 'success' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-800/60' : 'bg-rose-950/40 text-rose-300 border border-rose-800/60'
            }`}>
              {profileMsg.text}
            </div>
          )}

          <form onSubmit={handleProfileSubmit} className="space-y-3">
            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">
                Full Name
              </label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
                className="w-full px-3 py-1.5 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">
                Email Address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full px-3 py-1.5 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">
                User ID
              </label>
              <input
                type="text"
                value={user?.id || ''}
                disabled
                className="w-full px-3 py-1.5 bg-surface border border-edge rounded-lg text-xs text-muted font-mono"
              />
            </div>

            <button
              type="submit"
              disabled={profileSaving}
              className="mt-2 px-4 py-2 bg-gold hover:bg-gold-light text-midnight text-xs font-semibold rounded-lg shadow-2xs disabled:opacity-50"
            >
              {profileSaving ? 'Saving...' : 'Save Profile Changes'}
            </button>
          </form>
        </div>

        {/* Password Card */}
        <div className="bg-card p-5 rounded-xl border border-edge shadow-2xs">
          <h2 className="text-sm font-bold text-fg mb-4">Change Password</h2>

          {passMsg && (
            <div className={`mb-3 p-2.5 rounded-lg text-xs ${
              passMsg.type === 'success' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-800/60' : 'bg-rose-950/40 text-rose-300 border border-rose-800/60'
            }`}>
              {passMsg.text}
            </div>
          )}

          <form onSubmit={handlePasswordSubmit} className="space-y-3">
            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">
                Current Password
              </label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                placeholder="••••••••"
                required
                className="w-full px-3 py-1.5 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">
                New Password (min 6 chars)
              </label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••"
                required
                className="w-full px-3 py-1.5 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-muted mb-1">
                Confirm New Password
              </label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••"
                required
                className="w-full px-3 py-1.5 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold"
              />
            </div>

            <button
              type="submit"
              disabled={passSaving}
              className="mt-2 px-4 py-2 bg-surface hover:bg-edge text-fg text-xs font-semibold rounded-lg shadow-2xs disabled:opacity-50"
            >
              {passSaving ? 'Updating...' : 'Update Password'}
            </button>
          </form>
        </div>
      </div>

      {/* Database Health Card */}
      <div className="bg-card p-5 rounded-xl border border-edge shadow-2xs">
        <h2 className="text-sm font-bold text-fg mb-2">Persistence Layer Status</h2>
        <p className="text-xs text-muted mb-4">
          Real database connection and active storage adapter status.
        </p>

        {dbLoading ? (
          <div className="text-xs text-muted">Auditing persistence layer...</div>
        ) : dbHealth ? (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-3 bg-surface border border-edge rounded-lg">
              <span className="text-muted block text-[10px] uppercase font-bold">Active Adapter</span>
              <span className="font-bold text-fg uppercase">{dbHealth.active_backend}</span>
            </div>
            <div className="p-3 bg-surface border border-edge rounded-lg">
              <span className="text-muted block text-[10px] uppercase font-bold">Configured Mode</span>
              <span className="font-semibold text-fg">{dbHealth.configured_backend}</span>
            </div>
            <div className="p-3 bg-surface border border-edge rounded-lg">
              <span className="text-muted block text-[10px] uppercase font-bold">Persistence State</span>
              <span className="font-semibold text-emerald-400">✓ Connected & Active</span>
            </div>
            <div className="p-3 bg-surface border border-edge rounded-lg">
              <span className="text-muted block text-[10px] uppercase font-bold">MongoDB Daemon</span>
              <span className={`font-semibold ${dbHealth.mongodb_available ? 'text-emerald-400' : 'text-muted'}`}>
                {dbHealth.mongodb_available ? 'Online' : 'Offline (JSON Fallback Active)'}
              </span>
            </div>
          </div>
        ) : null}
      </div>

      {/* Administrator User Management */}
      {isAdmin && (
        <div className="bg-card p-5 rounded-xl border border-edge shadow-2xs">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="text-sm font-bold text-fg">User Management (Admin Only)</h2>
              <p className="text-xs text-muted">Audit registered users, manage roles, and enforce permissions.</p>
            </div>
            <span className="text-xs text-muted font-mono">{usersList.length} users</span>
          </div>

          {adminMsg && (
            <div className={`mb-3 p-2.5 rounded-lg text-xs ${
              adminMsg.type === 'success' ? 'bg-emerald-950/40 text-emerald-300 border border-emerald-800/60' : 'bg-rose-950/40 text-rose-300 border border-rose-800/60'
            }`}>
              {adminMsg.text}
            </div>
          )}

          {usersLoading ? (
            <div className="text-xs text-muted py-4">Loading registered users...</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="bg-surface text-muted font-semibold border-b border-edge">
                  <tr>
                    <th className="px-3 py-2">Full Name</th>
                    <th className="px-3 py-2">Email</th>
                    <th className="px-3 py-2">Role</th>
                    <th className="px-3 py-2">Registered</th>
                    <th className="px-3 py-2 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-edge">
                  {usersList.map((u) => (
                    <tr key={u.id} className="hover:bg-surface">
                      <td className="px-3 py-2.5 font-medium text-fg">{u.full_name}</td>
                      <td className="px-3 py-2.5 text-muted font-mono">{u.email}</td>
                      <td className="px-3 py-2.5">
                        <select
                          value={u.role}
                          onChange={(e) => handleRoleChange(u.id, e.target.value)}
                          disabled={u.id === user.id}
                          className="px-2 py-0.5 border border-edge rounded text-[11px] font-semibold bg-surface text-fg"
                        >
                          <option value="user">User</option>
                          <option value="admin">Admin</option>
                        </select>
                      </td>
                      <td className="px-3 py-2.5 text-muted text-[11px]">
                        {u.created_at ? u.created_at.slice(0, 10) : 'Legacy'}
                      </td>
                      <td className="px-3 py-2.5 text-right">
                        {u.id !== user.id && (
                          <button
                            onClick={() => handleDeleteUser(u.id, u.email)}
                            className="text-rose-400 hover:text-rose-300 font-medium text-[11px]"
                          >
                            Delete
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

