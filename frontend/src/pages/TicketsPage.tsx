import { useEffect, useState } from 'react';
import { useAuthStore } from '@/stores/auth';
import api from '@/api/client';

interface Ticket {
  id: number;
  line: string;
  machine: string;
  description: string;
  priority: string;
  status: string;
  creator: string;
  timestamp: string;
  photos: string[];
}

export default function TicketsPage() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [showNew, setShowNew] = useState(false);
  const { role, hasPermission } = useAuthStore();

  const load = () => {
    api.get('/tickets').then((r) => setTickets(r.data));
  };

  useEffect(load, []);

  const closeTicket = async (id: number) => {
    if (!confirm('Close this ticket?')) return;
    await api.patch(`/tickets/${id}`, { status: 'CLOSED' });
    load();
  };

  const submitTicket = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const fd = new FormData(e.currentTarget);
    await api.post('/tickets', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    setShowNew(false);
    load();
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold">🎟 Tickets System</h2>
        {hasPermission('tickets:write') && (
          <button onClick={() => setShowNew(true)} className="bg-yellow-500 text-black px-4 py-2 rounded-lg font-bold hover:bg-yellow-600">
            + OPEN NEW TICKET
          </button>
        )}
      </div>

      {tickets.length === 0 && (
        <div className="bg-blue-50 border border-blue-200 text-blue-700 p-4 rounded-xl">
          No active tickets. Everything looks good!
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {tickets.map((t) => (
          <div
            key={t.id}
            className={`bg-white rounded-2xl shadow-sm p-5 border-l-8 ${
              t.priority === 'HIGH' ? 'border-red-500' : 'border-yellow-500'
            }`}
          >
            <div className="flex justify-between items-start">
              <span className="bg-slate-800 text-white px-3 py-1 rounded-lg text-sm">{t.line}</span>
              <span className="text-sm text-slate-400">{t.timestamp}</span>
            </div>
            <h4 className="font-bold text-lg mt-2">⚙️ {t.machine}</h4>
            <p className="text-slate-600 mt-1"><b>Issue:</b> {t.description}</p>

            {t.photos.length > 0 && (
              <div className="flex gap-2 mt-3">
                {t.photos.map((p, i) => (
                  <a key={i} href={p} target="_blank" rel="noreferrer">
                    <img src={p} alt="" className="w-20 h-20 object-cover rounded-lg border" />
                  </a>
                ))}
              </div>
            )}

            <div className="flex justify-between items-end mt-4">
              <span className="text-xs text-slate-400 uppercase">By: {t.creator}</span>
              {hasPermission('tickets:close') ? (
                <button
                  onClick={() => closeTicket(t.id)}
                  className="bg-green-100 text-green-700 border border-green-400 px-3 py-1 rounded-lg text-sm font-bold hover:bg-green-200"
                >
                  CLOSE TICKET
                </button>
              ) : (
                <span className="bg-yellow-100 text-yellow-700 px-3 py-1 rounded-lg text-sm font-bold">OPEN</span>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* New Ticket Modal */}
      {showNew && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-full max-w-md shadow-2xl">
            <h3 className="text-lg font-bold mb-4">Open Maintenance Ticket</h3>
            <form onSubmit={submitTicket} className="flex flex-col gap-3">
              <input name="line" placeholder="Production Line *" required className="border rounded-lg p-2" />
              <input name="machine" placeholder="Machine *" required className="border rounded-lg p-2" />
              <textarea name="description" placeholder="Describe the problem..." required rows={3} className="border rounded-lg p-2" />
              <div className="grid grid-cols-2 gap-2">
                <select name="priority" className="border rounded-lg p-2">
                  <option value="NORMAL">Normal</option>
                  <option value="HIGH">URGENT / HIGH</option>
                </select>
                <select name="creator" className="border rounded-lg p-2">
                  <option value="MAINTENANCE">Maintenance</option>
                  <option value="OPERATOR">Operator</option>
                  <option value="SUPERVISOR">Supervisor</option>
                </select>
              </div>
              <input name="file1" type="file" accept="image/*" className="border rounded-lg p-2" />
              <input name="file2" type="file" accept="image/*" className="border rounded-lg p-2" />
              <div className="flex gap-2 mt-2">
                <button type="button" onClick={() => setShowNew(false)} className="flex-1 bg-slate-200 py-2 rounded-lg font-semibold">Cancel</button>
                <button type="submit" className="flex-1 bg-yellow-500 text-black py-2 rounded-lg font-bold hover:bg-yellow-600">SUBMIT</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
