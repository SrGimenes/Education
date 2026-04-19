import { useAuthStore } from '@/stores/auth';
import { useNotificationStore } from '@/stores/notifications';

export function useLogout() {
  const logout = useAuthStore((s) => s.logout);
  const disconnect = useNotificationStore((s) => s.disconnect);
  return () => {
    disconnect();
    logout();
  };
}
