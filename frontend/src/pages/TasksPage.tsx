import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuthStore } from '@/stores/auth';
import api from '@/api/client';

interface Task {
  id: number;
  part: string;
  activity: string;
  frequency: number;
  due_date: string;
  is_expired: boolean;
  is_reported: boolean;
}

export default function TasksPage() {
  const { lineName, machineName } = useParams<{ lineName: string; machineName: string }>();
  const [tasks, setTasks] = useState<Task[]>([]);
  const hasPermission = useAuthStore((s) => s.hasPermission);

  const navigate = useNavigate();

  const load = () => {
    if (lineName && machineName) {
      api.get(`/machines/${encodeURIComponent(lineName)}/${encodeURIComponent(machineName)}`).then((r) => setTasks(r.data));
    }
  };

  useEffect(load, [lineName, machineName]);

  const completeTask = async (taskId: number, generateWord: boolean) => {
    const res = await api.post(`/tasks/${taskId}/complete`, { generate_word: generateWord }, {
      responseType: generateWord ? 'blob' : 'json',
    });
    if (generateWord) {
      const url = URL.createObjectURL(res.data);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Checklist_${machineName}.docx`;
      a.click();
      URL.revokeObjectURL(url);
    }
    load();
  };

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">
        <button onClick={() => navigate(`/lines/${encodeURIComponent(lineName!)}`)} className="mr-3 hover:opacity-70">⬅</button>
        {machineName}
      </h2>
      <div className="flex flex-col gap-4">
        {tasks.map((t) => (
          <div
            key={t.id}
            className={`bg-white rounded-2xl shadow-sm p-5 border-l-8 ${
              t.is_expired ? 'border-red-500 bg-red-50' : 'border-blue-500'
            }`}
          >
            <div className="flex justify-between items-start">
              <div>
                <h4 className="font-bold text-lg">🔧 {t.part}</h4>
                <p className="text-slate-600 mt-1">{t.activity}</p>
                <p className={`text-sm mt-2 ${t.is_expired ? 'text-red-600 font-bold uppercase' : 'text-slate-400'}`}>
                  Due: {t.due_date}
                </p>
              </div>
              <span className="bg-slate-200 text-slate-600 px-3 py-1 rounded-lg text-sm">
                ⏱ Every {t.frequency}d
              </span>
            </div>
            {hasPermission('maintenance:complete') && (
              <button
                onClick={() => {
                  const gen = confirm('Generate Word Checklist?');
                  completeTask(t.id, gen);
                }}
                className="mt-4 bg-green-600 text-white px-4 py-2 rounded-lg font-semibold hover:bg-green-700 transition-all"
              >
                ✅ LOG INTERVENTION
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
