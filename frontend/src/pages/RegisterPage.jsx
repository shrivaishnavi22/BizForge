/**
 * RegisterPage — User account creation form for BizForge AI.
 */
import { useState } from 'react';
import { useAuth } from '../context/AuthContext';

export function RegisterPage({ onSwitchToLogin }) {
  const { register } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!fullName || !email || !password) {
      setError('Please fill in all required fields.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters long and contain letters and numbers.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setLoading(true);
    setError(null);
    const res = await register({
      full_name: fullName,
      email,
      password,
    });
    setLoading(false);

    if (!res.success) {
      setError(res.error || 'Failed to create user account.');
    }
  }

  return (
    <div className="min-h-screen bg-midnight flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md">
        <div className="flex items-center justify-center gap-2.5 mb-2">
          <div className="w-10 h-10 rounded-xl bg-gold flex items-center justify-center shadow-md">
            <svg className="w-5 h-5 text-midnight" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          </div>
          <span className="text-fg text-2xl font-bold tracking-tight">BizForge AI</span>
        </div>
        <h2 className="text-center text-sm text-muted">
          Create an account to start generating software
        </h2>
      </div>

      <div className="mt-6 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-card py-8 px-6 shadow-xl rounded-xl sm:px-10 border border-edge">
          {error && (
            <div className="mb-4 bg-rose-950/40 border border-rose-800/60 text-rose-300 px-3.5 py-2.5 rounded-lg text-xs flex items-center justify-between">
              <span>{error}</span>
              <button onClick={() => setError(null)} className="text-rose-400 hover:text-rose-300 font-bold ml-2">
                ✕
              </button>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-fg mb-1">
                Full Name
              </label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Jane Developer"
                required
                className="w-full px-3 py-2 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-fg mb-1">
                Email Address
              </label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="jane@example.com"
                required
                className="w-full px-3 py-2 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-fg mb-1">
                Password
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 8 characters (letters + numbers)"
                required
                className="w-full px-3 py-2 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-fg mb-1">
                Confirm Password
              </label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter password"
                required
                className="w-full px-3 py-2 bg-surface border border-edge rounded-lg text-xs text-fg focus:outline-none focus:ring-2 focus:ring-gold focus:border-transparent"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 bg-gold hover:bg-gold-light text-midnight text-xs font-semibold rounded-lg shadow-sm transition-colors disabled:opacity-50 flex items-center justify-center gap-2 mt-2"
            >
              {loading ? (
                <>
                  <div className="w-3.5 h-3.5 border-2 border-midnight border-t-transparent rounded-full animate-spin" />
                  <span>Creating account...</span>
                </>
              ) : (
                <span>Register Account</span>
              )}
            </button>
          </form>

          <div className="mt-4 pt-4 border-t border-edge text-center">
            <span className="text-xs text-muted">Already registered? </span>
            <button
              type="button"
              onClick={onSwitchToLogin}
              className="text-xs text-gold hover:text-gold-light font-semibold"
            >
              Sign In →
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

