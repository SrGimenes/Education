import { useNotificationStore } from '@/stores/notifications';

export default function Header() {
  const notifications = useNotificationStore((s) => s.items);
  const latest = notifications[0];

  return (
    <header className="bg-white shadow-sm px-6 py-3 flex justify-between items-center">
      <h1 className="text-xl font-bold text-slate-800">MDS ADMIN</h1>
      <div className="flex items-center gap-4">
        {latest && (
          <span className="text-sm text-slate-600 bg-blue-50 px-3 py-1 rounded-full border border-blue-200 max-w-md truncate">
            🔔 {latest.message}
          </span>
        )}
        <span className="bg-blue-100 text-blue-800 text-xs font-bold px-3 py-1 rounded-full">
          {notifications.length} notifications
        </span>
      </div>
    </header>
  );
}
