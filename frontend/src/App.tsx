import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuthStore } from '@/stores/auth';
import Sidebar from '@/components/layout/Sidebar';
import Header from '@/components/layout/Header';
import LoginPage from '@/pages/LoginPage';
import LinesPage from '@/pages/LinesPage';
import MachinesPage from '@/pages/MachinesPage';
import TasksPage from '@/pages/TasksPage';
import CriticalPage from '@/pages/CriticalPage';
import InventoryPage from '@/pages/InventoryPage';
import HistoryPage from '@/pages/HistoryPage';
import TicketsPage from '@/pages/TicketsPage';

export default function App() {
  const accessToken = useAuthStore((s) => s.accessToken);

  if (!accessToken) {
    return <LoginPage />;
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <div className="flex-1 flex flex-col">
        <Header />
        <main className="flex-1 p-6">
          <Routes>
            <Route path="/lines" element={<LinesPage />} />
            <Route path="/lines/:lineName" element={<MachinesPage />} />
            <Route path="/lines/:lineName/machines/:machineName" element={<TasksPage />} />
            <Route path="/critical" element={<CriticalPage />} />
            <Route path="/inventory" element={<InventoryPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/tickets" element={<TicketsPage />} />
            <Route path="*" element={<Navigate to="/critical" replace />} />
          </Routes>
        </main>
      </div>
    </div>
  );
}
