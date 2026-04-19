import { useState } from 'react';
import { useAuthStore } from '@/stores/auth';
import { useNotificationStore } from '@/stores/notifications';
import api from '@/api/client';

const ROLES = ['MAINTENANCE&FITTER', 'MANAGER', 'SUPERVISOR', 'VISITOR'];

export default function LoginPage() {
  const [role, setRole] = useState(ROLES[0]);
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const login = useAuthStore((s) => s.login);
  const connectWs = useNotificationStore((s) => s.connect);

  const handleLogin = async () => {
    setError('');
    setLoading(true);
    try {
      const res = await api.post('/auth/login', { role, password });
      login(res.data.role, res.data.permissions, res.data.access_token, res.data.refresh_token);
      connectWs(res.data.access_token);
    } catch {
      setError('Access Denied!');
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-slate-800 flex items-center justify-center">
      <div className="bg-white rounded-2xl shadow-2xl p-8 w-full max-w-sm">
        <h2 className="text-center text-2xl font-bold text-slate-800 mb-6">MDS ACCESS</h2>

        <label className="block text-sm font-bold mb-1">Select Role</label>
        <select
          value={role}
          onChange={(e) => setRole(e.target.value)}
          className="w-full border rounded-lg p-3 mb-4"
        >
          {ROLES.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>

        {role !== 'VISITOR' && (
          <input
            type="password"
            placeholder="Enter Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleLogin()}
            className="w-full border rounded-lg p-3 mb-4"
          />
        )}

        {error && <p className="text-red-500 text-sm mb-3 text-center">{error}</p>}

        <button
          onClick={handleLogin}
          disabled={loading}
          className="w-full bg-blue-600 text-white font-bold py-3 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-all"
        >
          {loading ? '...' : 'LOGIN'}
        </button>
      </div>
    </div>
  );
}
