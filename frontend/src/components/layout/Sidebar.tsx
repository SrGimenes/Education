import { NavLink } from 'react-router-dom';
import { useAuthStore } from '@/stores/auth';
import { useLogout } from '@/hooks/useLogout';

const navItems = [
  { to: '/lines', label: '🏭 Production Lines', perm: 'maintenance:read' },
  { to: '/critical', label: '🚨 Critical Tasks', perm: 'maintenance:read' },
  { to: '/inventory', label: '📦 Spare Parts', perm: 'inventory:read' },
  { to: '/history', label: '📜 History Log', perm: 'maintenance:read' },
  { to: '/tickets', label: '🎟 Tickets', perm: 'tickets:read' },
];

export default function Sidebar() {
  const { role, hasPermission } = useAuthStore();
  const logout = useLogout();

  return (
    <aside className="w-64 min-h-screen bg-slate-800 text-white p-5 flex flex-col sticky top-0">
      <h2 className="text-center text-lg font-bold tracking-wide mb-4">🔧 MDS PANEL</h2>
      <hr className="border-slate-600 mb-4" />

      <nav className="flex flex-col gap-2 flex-1">
        {navItems.map((item) =>
          hasPermission(item.perm) ? (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `block px-4 py-3 rounded-xl font-semibold transition-all ${
                  isActive ? 'bg-blue-600 text-white' : 'bg-slate-700 hover:bg-slate-600'
                }`
              }
            >
              {item.label}
            </NavLink>
          ) : null
        )}
      </nav>

      <div className="border-t border-slate-600 pt-4 mt-4">
        <button
          onClick={logout}
          className="w-full px-4 py-3 rounded-xl bg-slate-700 hover:bg-slate-600 font-semibold transition-all"
        >
          🔒 Logout
        </button>
        <p className="text-center text-xs opacity-50 mt-3">Role: {role}</p>
      </div>
    </aside>
  );
}
