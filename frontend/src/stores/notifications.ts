import { create } from 'zustand';

export interface Notification {
  type: string;
  message: string;
  data: Record<string, unknown>;
}

interface NotifState {
  items: Notification[];
  ws: WebSocket | null;
  connect: (token: string) => void;
  disconnect: () => void;
  addNotification: (n: Notification) => void;
}

export const useNotificationStore = create<NotifState>((set, get) => ({
  items: [],
  ws: null,
  connect: (token) => {
    const proto = window.location.protocol === 'https:' ? 'wss' : 'ws';
    const ws = new WebSocket(`${proto}://${window.location.host}/ws/notifications?token=${token}`);
    ws.onmessage = (e) => {
      const n = JSON.parse(e.data) as Notification;
      set((s) => ({ items: [n, ...s.items].slice(0, 100) }));
    };
    ws.onclose = () => set({ ws: null });
    set({ ws });
  },
  disconnect: () => {
    get().ws?.close();
    set({ ws: null, items: [] });
  },
  addNotification: (n) => set((s) => ({ items: [n, ...s.items].slice(0, 100) })),
}));
