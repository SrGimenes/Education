import { useEffect, useState } from 'react';
import { useAuthStore } from '@/stores/auth';
import api from '@/api/client';

interface CriticalTask {
  id: number;
  line: string;
  machine: string;
  part: string;
  activity: string;
  frequency: number;
  due_date: string;
  is_reported: boolean;
}

export default function CriticalPage() {
  const [tasks, setTasks] = useState<CriticalTask[]>([]);
  const [filterLine, setFilterLine] = useState('ALL');
  const [filterStatus, setFilterStatus] = useState('ALL');
  const { role, hasPermission } = useAuthStore();

  const load = () => {
    api.get('/tasks/expired').then((r) => setTasks(r.data));
  };

  useEffect(load, []);

  const lines = [...new Set(tasks.map((t) => t.line))];

  const filtered = tasks.filter((t) => {
    if (filterLine !== 'ALL' && t.line !== filterLine) return false;
    if (filterStatus === 'SIGNALED' && !t.is_reported) return false;
    if (filterStatus === 'NOT_SIGNALED' && t.is_reported) return false;
    return true;
  });

  const reportDone = async (taskId: number) => {
    await api.post(`/tasks/${taskId}/report-done`);
    load();
  };

  const completeTask = async (taskId: number) => {
    const gen = confirm('Generate Word Checklist?');
    await api.post(`/tasks/${taskId}/complete`, { generate_word: gen }, {
      responseType: gen ? 'blob' : 'json',
    });
    if (gen) {
      // handled by blob response
    }
    load();
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-red-600 mb-6">🚨 Critical Tasks</h2>

      <div className="bg-white rounded-2xl shadow-sm p-5 mb-6 flex gap-4 flex-wrap">
        <select value={filterLine} onChange={(e) => setFilterLine(e.target.value)} className="border rounded-lg p-2 flex-1 min-w-[150px]">
          <option value="ALL">All Lines</option>
          {lines.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
        <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)} className="border rounded-lg p-2 flex-1 min-w-[150px]">
          <option value="ALL">All Status</option>
          <option value="SIGNALED">Reported</option>
          <option value="NOT_SIGNALED">To Report</option>
        </select>
      </div>

      {filtered.length === 0 && (
        <div className="bg-green-50 border border-green-200 text-green-700 p-4 rounded-xl">
          No expired tasks found!
        </div>
      )}

      <div className="flex flex-col gap-4">
        {filtered.map((t) => (
          <div
            key={t.id}
            className={`bg-white rounded-2xl shadow-sm p-5 border-l-8 ${
              t.is_reported ? 'border-green-500 opacity-80' : 'border-red-500 bg-red-50'
            }`}
          >
            <div className="flex justify-between items-start mb-2">
              <div className="flex gap-2">
                <span className="bg-blue-600 text-white px-3 py-1 rounded-lg text-sm">{t.line}</span>
                <span className="bg-slate-800 text-white px-3 py-1 rounded-lg text-sm">{t.machine}</span>
              </div>
              <span className="bg-slate-200 text-slate-600 px-3 py-1 rounded-lg text-sm">Every {t.frequency}d</span>
            </div>
            <h4 className={`font-bold text-lg mt-2 ${t.is_reported ? 'text-green-700' : 'text-red-700'}`}>
              🔧 {t.part}
            </h4>
            <p className="text-slate-600">{t.activity}</p>
            <p className="text-red-600 font-bold text-sm mt-1 uppercase">Expired: {t.due_date}</p>

            <div className="mt-4">
              {hasPermission('maintenance:complete') && (
                <button
                  onClick={() => completeTask(t.id)}
                  className="bg-red-600 text-white px-4 py-2 rounded-lg font-semibold hover:bg-red-700 w-full transition-all"
                >
                  LOG MAINTENANCE (OFFICIAL)
                </button>
              )}
              {role === 'MAINTENANCE&FITTER' && !hasPermission('maintenance:complete') && (
                t.is_reported ? (
                  <div className="text-center text-green-600 font-bold p-2 border border-green-400 rounded-lg bg-green-50">
                    ✅ ALREADY MARKED DONE
                  </div>
                ) : (
                  <button
                    onClick={() => reportDone(t.id)}
                    className="bg-yellow-500 text-black px-4 py-2 rounded-lg font-bold hover:bg-yellow-600 w-full transition-all"
                  >
                    MARK AS DONE (NOTIFY MANAGER)
                  </button>
                )
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
