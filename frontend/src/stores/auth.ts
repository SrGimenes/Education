import { create } from 'zustand';

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  role: string | null;
  permissions: string[];
  setTokens: (access: string, refresh: string) => void;
  login: (role: string, permissions: string[], access: string, refresh: string) => void;
  logout: () => void;
  hasPermission: (p: string) => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  accessToken: null,
  refreshToken: null,
  role: null,
  permissions: [],
  setTokens: (access, refresh) => set({ accessToken: access, refreshToken: refresh }),
  login: (role, permissions, access, refresh) =>
    set({ role, permissions, accessToken: access, refreshToken: refresh }),
  logout: () =>
    set({ accessToken: null, refreshToken: null, role: null, permissions: [] }),
  hasPermission: (p) => get().permissions.includes(p),
}));
